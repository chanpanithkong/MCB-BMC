from datetime import datetime, timezone
import re
from typing import Any, Dict, Optional
import uuid
from fastapi import APIRouter, Cookie, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, get_current_user
from app.core.exceptions import AppException, not_found, unauthorized
from app.core.security import (
    build_totp_uri,
    change_token_fits,
    create_access_token,
    create_change_token,
    create_refresh_token,
    decode_token,
    generate_totp_secret,
    verify_password,
    verify_totp_code,
)
from app.models.auth import LoginHistory, RefreshToken, Role, User
from app.schemas.common import ok
from app.services.accounts import DEMO_PASSWORDS, end_sessions, set_password
from app.services.common import record_audit_log
from app.services.seed import SEED_USERS

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Simple in-memory sliding window rate limiter for /auth/login (SEC-003: max 10 attempts/min per IP)
_login_attempts: Dict[str, list[float]] = {}


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=1, max_length=128)
    totp_code: Optional[str] = None


class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None


class LanguagePrefRequest(BaseModel):
    preferred_lang: str = Field(..., pattern="^(en|km)$")


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class NewPasswordRequest(BaseModel):
    change_token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)


def _serialize_user(user: User, perms: Dict[str, Dict[str, bool]]) -> Dict[str, Any]:
    return {
        "id": str(user.id),
        "username": user.username,
        "email": user.email,
        "full_name_en": user.full_name_en,
        "full_name_km": user.full_name_km,
        "phone": user.phone,
        "role_code": user.role.code,
        "role_name_en": user.role.name_en,
        "role_name_km": user.role.name_km,
        "branch_id": str(user.branch_id) if user.branch_id else None,
        "preferred_lang": user.preferred_lang,
        "mfa_enabled": user.mfa_enabled,
        "permissions": perms,
    }


def _extract_perms(role: Role) -> Dict[str, Dict[str, bool]]:
    perms: Dict[str, Dict[str, bool]] = {}
    for p in role.permissions:
        perms[p.module] = {
            "can_view": p.can_view,
            "can_create": p.can_create,
            "can_update": p.can_update,
            "can_delete": p.can_delete,
            "can_approve": p.can_approve,
            "can_reject": p.can_reject,
            "can_process": p.can_process,
            "can_reverse": p.can_reverse,
            "can_cancel": p.can_cancel,
            "can_export": p.can_export,
            "can_manage": p.can_manage,
        }
    return perms


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    ip = get_client_ip(request)
    now_ts = datetime.now(timezone.utc).timestamp()
    recent = [t for t in _login_attempts.get(ip, []) if now_ts - t < 60]
    if len(recent) >= 30:
        raise unauthorized("ERR_RATE_LIMITED", "Too many login attempts. Please retry in 1 minute.")
    recent.append(now_ts)
    _login_attempts[ip] = recent

    stmt = (
        select(User)
        .options(selectinload(User.role).selectinload(Role.permissions))
        .where((User.username == payload.username) | (User.email == payload.username))
    )
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()
    ua = request.headers.get("User-Agent", "")

    if not user or not verify_password(payload.password, user.password_hash):
        db.add(
            LoginHistory(
                user_id=user.id if user else None,
                username_attempted=payload.username,
                ip_address=ip,
                user_agent=ua,
                success=False,
                failure_reason="Invalid username or password",
            )
        )
        await db.commit()
        raise unauthorized("INVALID_CREDS", "Invalid username or password")

    if not user.is_active:
        db.add(
            LoginHistory(
                user_id=user.id,
                username_attempted=payload.username,
                ip_address=ip,
                user_agent=ua,
                success=False,
                failure_reason="Account deactivated",
            )
        )
        await db.commit()
        raise unauthorized("INVALID_CREDS", "Account is deactivated")

    if user.mfa_enabled:
        if not payload.totp_code:
            return ok({"mfa_required": True, "username": user.username})
        if not verify_totp_code(user.mfa_secret or "", payload.totp_code):
            db.add(
                LoginHistory(
                    user_id=user.id,
                    username_attempted=payload.username,
                    ip_address=ip,
                    user_agent=ua,
                    success=False,
                    failure_reason="Invalid MFA code",
                )
            )
            await db.commit()
            raise unauthorized("INVALID_MFA", "Invalid 6-digit authenticator code")

    if payload.password in DEMO_PASSWORDS and not get_settings().ALLOW_DEMO_LOGINS:
        raise AppException(403, "ERR_DEMO_PASSWORD", "Demo passwords do not work here. Ask the administrator for a password.",
                           "ពាក្យសម្ងាត់សាកល្បងមិនអាចប្រើនៅទីនេះទេ។ សូមសុំពាក្យសម្ងាត់ពីអ្នកគ្រប់គ្រង។")
    if user.must_change_password:
        return ok({"password_change_required": True, "change_token": create_change_token(str(user.id), user.password_hash)})
    return ok(await _start_session(db, user, request, response, payload.username))


@router.post("/login/new-password")
async def replace_temporary_password(payload: NewPasswordRequest, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    """Second step after a temporary password: the person chooses their own and is signed in."""
    try:
        claims = decode_token(payload.change_token)
        user_id = uuid.UUID(claims["sub"])
    except Exception:
        raise unauthorized("ERR_CHANGE_EXPIRED", "This step has expired. Please sign in again.")
    stmt = select(User).options(selectinload(User.role).selectinload(Role.permissions)).where(User.id == user_id)
    user = (await db.execute(stmt.with_for_update(of=User))).scalar_one_or_none()
    if not user or not user.is_active or not user.must_change_password or not change_token_fits(claims, user.password_hash):
        raise unauthorized("ERR_CHANGE_EXPIRED", "This step has expired. Please sign in again.")
    set_password(user, payload.new_password, temporary=False)
    await end_sessions(db, user.id)
    await _audit(db, request, user, "PASSWORD_CHANGE")
    return ok(await _start_session(db, user, request, response, user.username))


@router.get("/demo-accounts")
async def demo_accounts():
    """Buttons on the sign-in page of a test system. A real system answers with an empty list."""
    if not get_settings().ALLOW_DEMO_LOGINS:
        return ok([])
    return ok([{"username": u, "password": p, "role": role, "name_en": en, "name_km": km} for u, p, role, en, km, _ in SEED_USERS])


async def _audit(db: AsyncSession, request: Request, user: User, action: str) -> None:
    await record_audit_log(db, user_id=user.id, role_code=user.role.code, client_ip=get_client_ip(request), endpoint=str(request.url.path),
                           action=action, entity_type="User", entity_id=str(user.id))


async def _start_session(db: AsyncSession, user: User, request: Request, response: Response, username: str) -> Dict[str, Any]:
    perms = _extract_perms(user.role)
    refresh_token, jti, expires_at = create_refresh_token(str(user.id))
    family_id = decode_token(refresh_token)["family"]
    db.add(RefreshToken(user_id=user.id, jti=jti, family_id=family_id, expires_at=expires_at))
    user.last_login_at = datetime.now(timezone.utc)
    db.add(LoginHistory(user_id=user.id, username_attempted=username, ip_address=get_client_ip(request),
                        user_agent=request.headers.get("User-Agent", ""), success=True))
    await db.commit()
    _set_cookie(request, response, refresh_token)
    return {
        "access_token": _access_token(user, perms, family_id),
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": _serialize_user(user, perms),
        "permissions": perms,
    }


def _access_token(user: User, perms: Dict[str, Any], session_id: str) -> str:
    return create_access_token(subject=str(user.id), role_code=user.role.code, permissions=perms,
                               branch_id=str(user.branch_id) if user.branch_id else None, session_id=session_id)


def _set_cookie(request: Request, response: Response, refresh_token: str) -> None:
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, samesite="strict", max_age=7 * 24 * 3600,
                        secure=request.headers.get("X-Forwarded-Proto") == "https")


@router.post("/refresh")
async def refresh_access_token(
    request: Request,
    response: Response,
    body: Optional[RefreshRequest] = None,
    refresh_token_cookie: Optional[str] = Cookie(default=None, alias="refresh_token"),
    db: AsyncSession = Depends(get_db),
):
    # The token that the app names comes first: at the same address the cookie may belong to another person
    raw_token = (body.refresh_token if body else None) or refresh_token_cookie
    if not raw_token:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Missing refresh token")
    try:
        payload = decode_token(raw_token)
    except Exception:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise unauthorized("ERR_TOKEN_EXPIRED", "Invalid token type")

    jti = payload.get("jti")
    res = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    stored = res.scalar_one_or_none()
    if not stored or stored.revoked:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Refresh token revoked or unknown")

    stored.revoked = True
    user_stmt = (
        select(User)
        .options(selectinload(User.role).selectinload(Role.permissions))
        .where(User.id == stored.user_id)
    )
    ures = await db.execute(user_stmt)
    user = ures.scalar_one_or_none()
    if not user or not user.is_active:
        await db.commit()
        raise unauthorized("ERR_TOKEN_EXPIRED", "User inactive")

    perms = _extract_perms(user.role)
    new_access = _access_token(user, perms, stored.family_id)
    new_refresh, new_jti, new_exp = create_refresh_token(str(user.id), family_id=stored.family_id)
    db.add(RefreshToken(user_id=user.id, jti=new_jti, family_id=stored.family_id, expires_at=new_exp))
    await db.commit()

    _set_cookie(request, response, new_refresh)
    return ok({"access_token": new_access, "refresh_token": new_refresh, "token_type": "bearer"})


@router.post("/logout")
async def logout(response: Response, current_user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Ends the session of the caller, whether its refresh token is in a cookie or only in the app."""
    await db.execute(update(RefreshToken).where(RefreshToken.family_id == current_user.session_id).values(revoked=True))
    await db.commit()
    response.delete_cookie("refresh_token")
    return ok({"logged_out": True})


@router.get("/me")
async def get_me(current_user: CurrentUser = Depends(get_current_user)):
    return ok(_serialize_user(current_user.user, current_user.permissions))


@router.patch("/me/language")
async def update_my_language(
    payload: LanguagePrefRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    current_user.user.preferred_lang = payload.preferred_lang
    await db.commit()
    return ok({"preferred_lang": current_user.user.preferred_lang})


@router.post("/change-password")
async def change_my_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.user.password_hash):
        raise unauthorized("INVALID_CREDS", "Current password is incorrect")
    set_password(current_user.user, payload.new_password, temporary=False)
    await end_sessions(db, current_user.id, keep=current_user.session_id)
    await _audit(db, request, current_user.user, "PASSWORD_CHANGE")
    await db.commit()
    return ok({"changed": True})


@router.get("/login-history")
async def list_my_login_history(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(LoginHistory)
            .where(LoginHistory.user_id == current_user.id)
            .order_by(LoginHistory.created_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return ok(
        [
            {
                "id": str(r.id),
                "username_attempted": r.username_attempted,
                "ip_address": r.ip_address,
                "user_agent": r.user_agent,
                "success": r.success,
                "failure_reason": r.failure_reason,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    )


class MfaCodeRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=12)


class MfaDisableRequest(BaseModel):
    password: str = Field(..., min_length=1)


@router.post("/mfa/setup")
async def setup_mfa(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    secret = generate_totp_secret()
    current_user.user.mfa_secret = secret
    await db.commit()
    return ok(
        {
            "secret": secret,
            "otpauth_uri": build_totp_uri(current_user.user.username, secret),
        }
    )


@router.post("/mfa/enable")
async def enable_mfa(
    payload: MfaCodeRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not current_user.user.mfa_secret or not verify_totp_code(current_user.user.mfa_secret, payload.code):
        raise unauthorized("INVALID_MFA", "Invalid 6-digit verification code")
    current_user.user.mfa_enabled = True
    await db.commit()
    return ok({"mfa_enabled": True})


@router.post("/mfa/disable")
async def disable_mfa(
    payload: MfaDisableRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.password, current_user.user.password_hash):
        raise unauthorized("INVALID_CREDS", "Password is incorrect")
    current_user.user.mfa_enabled = False
    current_user.user.mfa_secret = None
    await db.commit()
    return ok({"mfa_enabled": False})


@router.get("/sessions")
async def list_my_sessions(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    rows = (
        await db.execute(
            select(RefreshToken)
            .where(RefreshToken.user_id == current_user.id, RefreshToken.revoked == False, RefreshToken.expires_at > now)
            .order_by(RefreshToken.created_at.desc())
        )
    ).scalars().all()
    return ok(
        [
            {
                "id": str(r.id),
                "family_id": r.family_id[:12],
                "created_at": r.created_at.isoformat(),
                "expires_at": r.expires_at.isoformat(),
            }
            for r in rows
        ]
    )


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rt = (
        await db.execute(select(RefreshToken).where(RefreshToken.id == session_id, RefreshToken.user_id == current_user.id))
    ).scalar_one_or_none()
    if not rt:
        raise not_found("Session")
    rt.revoked = True
    await db.commit()
    return ok({"revoked": True, "id": str(rt.id)})

"""Sign-in, enrolment, sessions and the own account (M01, SEC-01 to SEC-04, SEC-28)."""
import hmac
import io
import uuid
from datetime import timedelta
from typing import Any, Dict, Optional
from urllib.parse import urlsplit

import segno
from fastapi import APIRouter, Cookie, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.notifications import notify
from app.core import tenancy
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, get_current_user, load_rights, session_over
from app.core.exceptions import AppException, not_found, unauthorized, unprocessable
from app.core.security import (
    build_totp_uri, change_token_fits, create_access_token, create_change_token, data_cipher, decode_token, digest, generate_totp_secret, hash_password, new_opaque_token,
    sign_token, verify_password, verify_totp_code,
)
from app.models.auth import LoginHistory, RefreshToken, Tenant, User, UserSession
from app.models.base import as_utc, utc_now
from app.models.licensing import OperationYear
from app.models.operations import FederatedIdentity, IdentityProvider
from app.schemas.common import ok
from app.services import sso
from app.services.accounts import DEMO_PASSWORDS, end_sessions, mark_enrolled, set_password
from app.services.common import emit_event, record_audit_log
from app.services.engine import RESOURCES
from app.services.policy import LANGUAGE_TAG
from app.services.seed_users import SEED_USERS

router = APIRouter(prefix="/auth", tags=["Authentication"])
session_paths = APIRouter(prefix="/sessions", tags=["Sessions"])

_login_attempts: Dict[str, list[float]] = {}      # address -> times of the last minute
MAX_FAILURES, LOCK_FOR = 5, timedelta(minutes=15)
REUSE_GRACE = timedelta(seconds=30)               # two tabs may ask for a new token at the same moment
_NOBODY = hash_password("nobody-has-this-password")


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=1, max_length=128)
    totp_code: Optional[str] = Field(default=None, max_length=12)


class LanguagePrefRequest(BaseModel):
    preferred_lang: str = Field(..., pattern=LANGUAGE_TAG, max_length=20)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class NewPasswordRequest(BaseModel):
    change_token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)


class EnrolRequest(BaseModel):
    setup_token: str = Field(..., min_length=10)
    code: str = Field(..., min_length=6, max_length=12)


class CodeRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=12)


class PasswordRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


class SsoFinish(BaseModel):
    code: str = Field(..., min_length=1, max_length=4000)
    state: str = Field(..., min_length=10, max_length=200)


# ─── Helpers ───────────────────────────────────────────────────────────────
def _expired() -> AppException:
    return unauthorized("ERR_CHANGE_EXPIRED", "This step has expired. Please sign in again.")


def limit_attempts(request: Request) -> None:
    now, ip = utc_now().timestamp(), get_client_ip(request)
    recent = [t for t in _login_attempts.get(ip, []) if now - t < 60]
    if len(recent) >= 30:
        raise AppException(429, "ERR_RATE_LIMITED", "Too many attempts. Please wait one minute.", "ព្យាយាមច្រើនដងពេក។ សូមរង់ចាំមួយនាទី។")
    _login_attempts[ip] = [*recent, now]
    if len(_login_attempts) > 5000:
        _login_attempts.clear()


def _history(request: Request, user: User, success: bool, reason: Optional[str] = None) -> LoginHistory:
    return LoginHistory(tenant_id=user.tenant_id, user_id=user.id, username_attempted=user.username, ip_address=get_client_ip(request),
                        user_agent=request.headers.get("User-Agent", "")[:500], success=success, failure_reason=reason)


async def _failed(db: AsyncSession, request: Request, user: User, reason: str) -> None:
    user.failed_logins += 1
    if user.failed_logins >= MAX_FAILURES:
        user.locked_until, user.failed_logins = utc_now() + LOCK_FOR, 0
        await emit_event(db, "users.locked", f"users:{user.id}", user.username)
        await notify(db, title="An account was locked", message=f"{user.username}: {MAX_FAILURES} failed attempts to sign in.", severity="WARNING", href="/users", role_code="ADMINISTRATOR", category="incident")
    db.add(_history(request, user, False, reason))
    await db.commit()


def _secret(user: User) -> str:
    return data_cipher().decrypt(user.mfa_secret.encode()).decode() if user.mfa_secret else ""


def new_factor(user: User) -> Dict[str, str]:
    """A secret for the authenticator app. It counts only after a code made with it was entered."""
    secret = generate_totp_secret()
    user.mfa_secret, user.mfa_enabled = data_cipher().encrypt(secret.encode()).decode(), False
    uri, out = build_totp_uri(user.username, secret), io.BytesIO()
    segno.make(uri, error="m").save(out, kind="svg", scale=5, border=2, xmldecl=False, dark="#000", light="#fff")
    return {"secret": secret, "otpauth_uri": uri, "qr_svg": out.getvalue().decode()}


async def _audit(db: AsyncSession, request: Request, user: User, action: str) -> None:
    await record_audit_log(db, user_id=user.id, role_code=None, client_ip=get_client_ip(request), endpoint=request.url.path, action=action, entity_type="users", entity_id=str(user.id), actor_ref=user.username)


async def _describe(db: AsyncSession, me: CurrentUser) -> Dict[str, Any]:
    """Who am I and what may I do. The screens hide what is not here; the server checks it again."""
    merged: Dict[str, str] = {}
    for letters in me.roles.values():
        for module, value in letters.items():
            merged[module] = "".join(c for c in "VCUMA" if c in merged.get(module, "") + value)
    year = (await db.execute(select(OperationYear.year_value).where(OperationYear.opens_on <= me.today(), OperationYear.closes_on >= me.today()).order_by(OperationYear.year_value).limit(1))).scalar_one_or_none()
    u = me.user
    return {
        "id": str(u.id), "username": u.username, "email": u.email, "full_name_en": u.full_name_en or u.username, "full_name_km": u.full_name_km, "phone": u.phone, "division": u.division, "position": u.position,
        "preferred_lang": u.preferred_lang, "mfa_enabled": u.mfa_enabled, "is_installation_admin": u.is_installation_admin,
        "roles": [{"code": c, "title": me.titles[c][0], "title_km": me.titles[c][1]} for c in sorted(me.roles)],
        "tenant": {"id": str(me.tenant.id), "office_code": me.tenant.office_code, "office_name": me.tenant.office_name, "read_only": me.tenant.read_only},
        "time_zone": str(me.zone), "today": me.today().isoformat(), "licence_year": year, "assurance": me.session.assurance if me.session else 1,
        "step_up_needed": get_settings().REQUIRE_MFA or bool(me.session and me.session.identity_provider_id), "permissions": merged,
        "resource_permissions": {path: "".join(c for c in "VCUMA" if me.has_permission(r.module, c, path)) for path, r in RESOURCES.items()},
    }


# Names of their own: cookies do not know ports, so another system on the same computer would overwrite a common name
REFRESH_COOKIE, CSRF_COOKIE = "mbl_refresh", "mbl_csrf"


def _csrf(raw: str) -> str:
    return digest(f"csrf:{raw}")[:43]


def _set_cookie(request: Request, response: Response, name: str, value: str, seconds: int, same_site: str = "strict", readable: bool = False) -> None:
    response.set_cookie(key=name, value=value, httponly=not readable, samesite=same_site, max_age=seconds, secure=request.headers.get("X-Forwarded-Proto") == "https", path="/" if readable else "/api")


async def _tokens(db: AsyncSession, request: Request, response: Response, session: UserSession) -> Dict[str, str]:
    raw = new_opaque_token()
    db.add(RefreshToken(tenant_id=session.tenant_id, session_id=session.id, token_digest=digest(raw)))
    left = int((as_utc(session.valid_until) - utc_now()).total_seconds())
    _set_cookie(request, response, REFRESH_COOKIE, raw, max(left, 1))           # SEC-03: no script can read it
    _set_cookie(request, response, CSRF_COOKIE, _csrf(raw), max(left, 1), readable=True)
    return {"access_token": create_access_token(str(session.user_id), str(session.tenant_id), str(session.id)), "token_type": "bearer"}


async def _start_session(db: AsyncSession, user: User, request: Request, response: Response, assurance: int, provider_id: Optional[uuid.UUID] = None) -> Dict[str, Any]:
    now = utc_now()
    await tenancy.bind(db, "tenant", user.tenant_id, user.id)
    tenant = await db.get(Tenant, user.tenant_id)
    if tenant is None or tenant.state != "REGISTERED":
        raise unauthorized("INVALID_CREDS", "Invalid username or password")
    session = UserSession(tenant_id=user.tenant_id, user_id=user.id, valid_until=now + timedelta(hours=get_settings().SESSION_MAX_HOURS), device_ref=(request.headers.get("User-Agent") or "unknown")[:200],
                          ip_address=get_client_ip(request), last_seen_at=now, assurance=assurance, identity_provider_id=provider_id, state="ACTIVE")
    db.add(session)
    user.last_login_at, user.failed_logins, user.locked_until = now, 0, None
    db.add(_history(request, user, True))
    await db.flush()
    tokens = await _tokens(db, request, response, session)
    await emit_event(db, "sessions.started", f"sessions:{session.id}", user.username, {"assurance": assurance})
    await db.commit()
    me = await load_rights(db, user)
    me.session = session
    return {**tokens, "user": await _describe(db, me)}


async def _after_password(db: AsyncSession, user: User, request: Request, response: Response, assurance: int) -> Dict[str, Any]:
    """The password is right and their own. What is still missing before a session?"""
    if get_settings().REQUIRE_MFA and not user.mfa_enabled:
        factor = new_factor(user)
        await db.commit()
        token = sign_token({"sub": str(user.id), "type": "enrol", "mark": digest(user.mfa_secret or "")[:24]}, timedelta(minutes=10))
        return {"mfa_setup_required": True, "setup_token": token, **factor}
    mark_enrolled(user)
    if not user.is_active:
        await db.commit()
        return {"waiting_for_activation": True}
    return await _start_session(db, user, request, response, assurance)


# ─── Sign-in ───────────────────────────────────────────────────────────────
@router.post("/login")
@session_paths.post("/login", summary="API-IAM-026: sign in")
async def login(payload: LoginRequest, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    limit_attempts(request)
    await tenancy.bind(db, "installation")
    user = (await db.execute(select(User).where(User.username == payload.username.strip().lower()).with_for_update())).scalar_one_or_none()
    wrong = unauthorized("INVALID_CREDS", "Invalid username or password")
    if user is None:
        verify_password(payload.password, _NOBODY)      # an unknown name takes as long as a known one
        raise wrong
    await tenancy.bind(db, "installation", user.tenant_id)
    if user.locked_until and as_utc(user.locked_until) > utc_now():
        db.add(_history(request, user, False, "Locked"))
        await db.commit()
        raise AppException(429, "ERR_LOCKED", "Too many wrong attempts. This account is locked for 15 minutes.", "ព្យាយាមខុសច្រើនដងពេក។ គណនីនេះត្រូវបានចាក់សោ ១៥ នាទី។")
    if not user.password_hash or not verify_password(payload.password, user.password_hash):
        await _failed(db, request, user, "Wrong password")
        raise wrong
    if user.state == "SUSPENDED" or (not user.is_active and user.state == "ACTIVE"):
        db.add(_history(request, user, False, "Suspended"))
        await db.commit()
        raise wrong
    if payload.password in DEMO_PASSWORDS and not get_settings().ALLOW_DEMO_LOGINS:
        raise AppException(403, "ERR_DEMO_PASSWORD", "Demo passwords do not work here. Ask the administrator for a password.",
                           "ពាក្យសម្ងាត់សាកល្បងមិនអាចប្រើនៅទីនេះទេ។ សូមសុំពាក្យសម្ងាត់ពីអ្នកគ្រប់គ្រង។")
    if user.mfa_enabled:
        if not payload.totp_code:
            return ok({"mfa_required": True, "username": user.username})
        if not verify_totp_code(_secret(user), payload.totp_code):
            await _failed(db, request, user, "Wrong code")
            raise unauthorized("INVALID_MFA", "Invalid 6-digit authenticator code")
    if user.must_change_password:
        return ok({"password_change_required": True, "change_token": create_change_token(str(user.id), user.password_hash)})
    return ok(await _after_password(db, user, request, response, 2 if user.mfa_enabled else 1))


async def _person_of(db: AsyncSession, token: str, kind: str) -> tuple[User, Dict[str, Any]]:
    try:
        claims = decode_token(token)
        user_id = uuid.UUID(claims["sub"])
    except Exception:
        raise _expired()
    await tenancy.bind(db, "installation")
    user = (await db.execute(select(User).where(User.id == user_id).with_for_update())).scalar_one_or_none()
    if user is None or claims.get("type") != kind or user.state == "SUSPENDED":
        raise _expired()
    await tenancy.bind(db, "installation", user.tenant_id)
    return user, claims


@router.post("/login/new-password")
async def replace_temporary_password(payload: NewPasswordRequest, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    """Second step after a temporary password: the person chooses their own."""
    user, claims = await _person_of(db, payload.change_token, "change")
    if not user.must_change_password or not change_token_fits(claims, user.password_hash):
        raise _expired()
    set_password(user, payload.new_password, temporary=False)
    await end_sessions(db, user.id)
    await _audit(db, request, user, "PASSWORD_CHANGE")
    return ok(await _after_password(db, user, request, response, 2 if user.mfa_enabled else 1))


@router.post("/login/enrol")
async def finish_enrolment(payload: EnrolRequest, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    """The first code of the authenticator app proves that the person really holds it."""
    limit_attempts(request)
    user, claims = await _person_of(db, payload.setup_token, "enrol")
    if user.mfa_enabled or claims.get("mark") != digest(user.mfa_secret or "")[:24]:
        raise _expired()
    if not verify_totp_code(_secret(user), payload.code):
        raise unauthorized("INVALID_MFA", "Invalid 6-digit authenticator code")
    user.mfa_enabled = True
    await _audit(db, request, user, "MFA_ENROLLED")
    return ok(await _after_password(db, user, request, response, 2))


@router.get("/demo-accounts")
async def demo_accounts():
    """Buttons on the sign-in page of a test system. A real system answers with an empty list."""
    if not get_settings().ALLOW_DEMO_LOGINS:
        return ok([])
    return ok([{"username": u, "password": p, "role": role or "INSTALLATION_ADMIN", "name_en": en, "name_km": km} for u, p, role, en, km, _, _ in SEED_USERS])


# ─── Sign-in of the organisation ───────────────────────────────────────────
@router.get("/sso/providers")
async def sso_providers(db: AsyncSession = Depends(get_db)):
    await tenancy.bind(db, "installation")
    rows = (await db.execute(select(IdentityProvider, Tenant.office_name).join(Tenant, Tenant.id == IdentityProvider.tenant_id).where(IdentityProvider.state == "CONNECTED", Tenant.state == "REGISTERED").order_by(Tenant.office_name))).all()
    return ok([{"id": str(p.id), "name": urlsplit(p.issuer).hostname, "authority": name} for p, name in rows])


def _redirect_uri(request: Request) -> str:
    scheme = request.headers.get("X-Forwarded-Proto") or request.url.scheme
    return f"{scheme if scheme in ('http', 'https') else 'https'}://{request.headers.get('host', '')}/login/sso"


@router.post("/sso/{provider_id}/start")
async def sso_start(provider_id: uuid.UUID, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    limit_attempts(request)
    await tenancy.bind(db, "installation")
    provider = (await db.execute(select(IdentityProvider).where(IdentityProvider.id == provider_id, IdentityProvider.state == "CONNECTED"))).scalar_one_or_none()
    if provider is None:
        raise not_found("Identity provider")
    state, nonce, verifier = new_opaque_token(), new_opaque_token(), new_opaque_token()
    url = await sso.start_url(provider, _redirect_uri(request), state, nonce, verifier)
    _set_cookie(request, response, "sso_flow", data_cipher().encrypt(sign_token({"type": "sso", "pid": str(provider.id), "state": state, "nonce": nonce, "verifier": verifier}, timedelta(minutes=10)).encode()).decode(), 600, same_site="lax")
    return ok({"url": url})


@router.post("/sso/finish")
async def sso_finish(payload: SsoFinish, request: Request, response: Response, sso_flow: Optional[str] = Cookie(default=None), db: AsyncSession = Depends(get_db)):
    limit_attempts(request)
    try:
        flow = decode_token(data_cipher().decrypt((sso_flow or "").encode()).decode())
        if flow["type"] != "sso" or flow["state"] != payload.state:
            raise ValueError
    except Exception:
        raise _expired()
    response.delete_cookie("sso_flow", path="/api")
    await tenancy.bind(db, "installation")
    provider = (await db.execute(select(IdentityProvider).where(IdentityProvider.id == uuid.UUID(flow["pid"]), IdentityProvider.state == "CONNECTED"))).scalar_one_or_none()
    if provider is None:
        raise _expired()
    await tenancy.bind(db, "installation", provider.tenant_id)
    subject = await sso.verified_subject(provider, payload.code, _redirect_uri(request), flow["nonce"], flow["verifier"])
    user = (await db.execute(select(User).join(FederatedIdentity, FederatedIdentity.user_id == User.id).where(
        FederatedIdentity.identity_provider_id == provider.id, FederatedIdentity.subject_ref == subject, User.tenant_id == provider.tenant_id))).scalar_one_or_none()
    if user is None or not user.is_active or not (await load_rights(db, user)).roles:
        await emit_event(db, "sso.denied", f"identity_providers:{provider.id}", "sso", {"known": user is not None})
        await db.commit()
        raise sso.refused()
    return ok(await _start_session(db, user, request, response, 1, provider.id))


# ─── Sessions ──────────────────────────────────────────────────────────────
def _same_origin(request: Request) -> bool:
    origin = request.headers.get("Origin")
    return not origin or origin in get_settings().CORS_ORIGINS or urlsplit(origin).netloc == request.headers.get("Host")


@router.post("/refresh")
@session_paths.post("/refresh", summary="API-IAM-027: renew the access token")
async def refresh_access_token(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    """SEC-09: the token comes from its cookie only, and a page of another site can neither read the second cookie nor send it as a header."""
    raw = request.cookies.get(REFRESH_COOKIE)
    if not raw:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Missing refresh token")
    if not _same_origin(request) or not hmac.compare_digest(request.headers.get("X-CSRF-Token", "").encode(), _csrf(raw).encode()):
        raise AppException(403, "CSRF_REFUSED", "This request did not come from the program. Please sign in again.", "សំណើនេះមិនបានមកពីកម្មវិធីទេ។ សូមចូលម្តងទៀត។")
    await tenancy.bind(db, "installation")
    over = unauthorized("ERR_TOKEN_EXPIRED", "Please sign in again")
    token = (await db.execute(select(RefreshToken).where(RefreshToken.token_digest == digest(raw)).with_for_update())).scalar_one_or_none()
    if token is None:
        raise over
    await tenancy.bind(db, "installation", token.tenant_id)
    now = utc_now()
    session = (await db.execute(select(UserSession).where(UserSession.id == token.session_id))).scalar_one()
    user = (await db.execute(select(User).where(User.id == session.user_id))).scalar_one()
    if session_over(session, now) or not user.is_active:
        raise over
    if token.used_at is not None and now - as_utc(token.used_at) > REUSE_GRACE:
        session.state = "REVOKED"          # somebody uses a copy of an old token
        await emit_event(db, "sessions.token_reused", f"sessions:{session.id}", user.username)
        await db.commit()
        raise over
    token.used_at = token.used_at or now
    session.last_seen_at = now
    tokens = await _tokens(db, request, response, session)
    await db.commit()
    return ok(tokens)


@router.post("/logout")
async def logout(response: Response, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    me.session.state = "REVOKED"
    await emit_event(db, "sessions.ended", f"sessions:{me.session.id}", me.username)
    await db.commit()
    response.delete_cookie(REFRESH_COOKIE, path="/api")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return ok({"logged_out": True})


@router.post("/step-up")
async def step_up(payload: CodeRequest, request: Request, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """FR-152: raises this session to the assurance that approvals and exports need."""
    limit_attempts(request)
    if not me.user.mfa_enabled:
        raise AppException(409, "ENROLMENT_REQUIRED", "Connect an authenticator app in My account first.", "សូមភ្ជាប់កម្មវិធីផ្ទៀងផ្ទាត់ក្នុង គណនីរបស់ខ្ញុំ ជាមុនសិន។")
    if not verify_totp_code(_secret(me.user), payload.code):
        await _failed(db, request, me.user, "Wrong code at step-up")
        raise AppException(403, "INVALID_MFA", "Invalid 6-digit authenticator code", "លេខកូដ ៦ ខ្ទង់មិនត្រឹមត្រូវ")
    me.session.assurance = 2
    await emit_event(db, "sessions.step_up", f"sessions:{me.session.id}", me.username)
    await db.commit()
    return ok({"assurance": 2})


# ─── Own account ───────────────────────────────────────────────────────────
@router.get("/me")
async def get_me(me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return ok(await _describe(db, me))


@router.patch("/me/language")
async def update_my_language(payload: LanguagePrefRequest, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    me.user.preferred_lang = payload.preferred_lang
    await db.commit()
    return ok({"preferred_lang": me.user.preferred_lang})


@router.post("/change-password")
async def change_my_password(payload: ChangePasswordRequest, request: Request, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    limit_attempts(request)
    if not verify_password(payload.current_password, me.user.password_hash):
        raise AppException(403, "INVALID_CREDS", "Current password is incorrect", "ពាក្យសម្ងាត់បច្ចុប្បន្នមិនត្រឹមត្រូវ")
    set_password(me.user, payload.new_password, temporary=False)
    await end_sessions(db, me.id, keep=me.session.id)
    await _audit(db, request, me.user, "PASSWORD_CHANGE")
    await db.commit()
    return ok({"changed": True})


@router.get("/login-history")
async def list_my_login_history(me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(LoginHistory).where(LoginHistory.user_id == me.id).order_by(LoginHistory.created_at.desc()).limit(30))).scalars()
    return ok([{"id": str(r.id), "ip_address": r.ip_address, "user_agent": r.user_agent, "success": r.success, "failure_reason": r.failure_reason, "created_at": as_utc(r.created_at).isoformat()} for r in rows])


@router.post("/mfa/setup")
async def setup_mfa(payload: PasswordRequest, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if me.user.mfa_enabled:
        raise AppException(409, "INVALID_STATE", "An authenticator is connected already. An administrator can start the enrolment again.", "កម្មវិធីផ្ទៀងផ្ទាត់ត្រូវបានភ្ជាប់រួចហើយ។")
    if not verify_password(payload.password, me.user.password_hash):
        raise AppException(403, "INVALID_CREDS", "Password is incorrect", "ពាក្យសម្ងាត់មិនត្រឹមត្រូវ")
    factor = new_factor(me.user)
    await db.commit()
    return ok(factor)


@router.post("/mfa/enable")
async def enable_mfa(payload: CodeRequest, request: Request, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    limit_attempts(request)
    if not me.user.mfa_secret or not verify_totp_code(_secret(me.user), payload.code):
        raise AppException(403, "INVALID_MFA", "Invalid 6-digit authenticator code", "លេខកូដ ៦ ខ្ទង់មិនត្រឹមត្រូវ")
    me.user.mfa_enabled, me.session.assurance = True, 2
    await _audit(db, request, me.user, "MFA_ENROLLED")
    await db.commit()
    return ok({"mfa_enabled": True})


@router.post("/mfa/disable")
async def disable_mfa(payload: PasswordRequest, request: Request, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if get_settings().REQUIRE_MFA:
        raise AppException(409, "INVALID_STATE", "Everybody here signs in with an authenticator. For a new phone, ask an administrator.", "មនុស្សគ្រប់គ្នានៅទីនេះចូលប្រើដោយកម្មវិធីផ្ទៀងផ្ទាត់។")
    if not verify_password(payload.password, me.user.password_hash):
        raise unprocessable("INVALID_CREDS", "Password is incorrect", "ពាក្យសម្ងាត់មិនត្រឹមត្រូវ")
    me.user.mfa_enabled, me.user.mfa_secret, me.session.assurance = False, None, 1
    await _audit(db, request, me.user, "MFA_REMOVED")
    await db.commit()
    return ok({"mfa_enabled": False})


@router.get("/sessions")
async def list_my_sessions(me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    now = utc_now()
    rows = (await db.execute(select(UserSession).where(UserSession.user_id == me.id, UserSession.state == "ACTIVE").order_by(UserSession.last_seen_at.desc()))).scalars()
    return ok([{"id": str(r.id), "device_ref": r.device_ref, "ip_address": r.ip_address, "current": r.id == me.session.id, "last_seen_at": as_utc(r.last_seen_at).isoformat(), "created_at": as_utc(r.created_at).isoformat(),
                "valid_until": as_utc(r.valid_until).isoformat()} for r in rows if not session_over(r, now)])


@router.delete("/sessions/{session_id}")
async def end_my_session(session_id: uuid.UUID, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(UserSession).where(UserSession.id == session_id, UserSession.user_id == me.id))).scalar_one_or_none()
    if row is None:
        raise not_found("Session")
    row.state = "REVOKED"
    await emit_event(db, "sessions.ended", f"sessions:{row.id}", me.username)
    await db.commit()
    return ok({"revoked": True, "id": str(row.id)})

from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, get_current_user, require_permission
from app.models.auth import AuditLog, LoginHistory
from app.models.base import as_utc
from app.schemas.common import ok
from app.services.common import get_system_settings, paginate, record_audit_log

router = APIRouter(tags=["Settings & Administration"])
FIELDS = ("org_name_en", "org_name_km", "logo_url", "address", "phone", "email", "default_lang", "timezone")


def _serialize(s) -> Dict[str, Any]:
    return {"id": str(s.id), **{f: getattr(s, f) for f in FIELDS}}


class SettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    org_name_en: Optional[str] = Field(default=None, min_length=2, max_length=150)
    org_name_km: Optional[str] = Field(default=None, min_length=2, max_length=150)
    logo_url: Optional[str] = Field(default=None, max_length=500, pattern=r"^(https://|/)[^\s]*$")
    address: Optional[str] = Field(default=None, max_length=500)
    phone: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=120)
    default_lang: Optional[str] = Field(default=None, pattern="^(en|km)$")
    timezone: Optional[str] = Field(default=None, max_length=40)

    @field_validator("timezone")
    @classmethod
    def _zone(cls, value):
        if value is not None:
            try:
                ZoneInfo(value)
            except Exception:
                raise ValueError("Unknown time zone. Use a name such as Asia/Phnom_Penh")
        return value


@router.get("/settings/public")
async def get_public_settings(db: AsyncSession = Depends(get_db), _: CurrentUser = Depends(get_current_user)):
    """Names and contacts of the own authority, for every signed-in person."""
    s = await get_system_settings(db)
    await db.commit()
    return ok(_serialize(s))


@router.get("/settings")
async def get_settings_full(_: CurrentUser = Depends(require_permission("settings", "view")), db: AsyncSession = Depends(get_db)):
    s = await get_system_settings(db)
    await db.commit()
    return ok(_serialize(s))


@router.patch("/settings")
async def update_settings(payload: SettingsUpdate, request: Request, me: CurrentUser = Depends(require_permission("settings", "update")), db: AsyncSession = Depends(get_db)):
    s = await get_system_settings(db)
    old, new = _serialize(s), payload.model_dump(exclude_unset=True)
    for k, v in new.items():
        setattr(s, k, v if v is not None or k == "logo_url" else getattr(s, k))
    await record_audit_log(db, user_id=me.id, role_code=me.role_code[:40], client_ip=get_client_ip(request), endpoint=request.url.path, action="UPDATE", entity_type="system_settings", entity_id=str(s.id),
                           old_values=old, new_values=new, actor_ref=me.username)
    await db.commit()
    return ok(_serialize(s))


@router.get("/audit-logs")
async def list_audit_logs(q: str = Query("", max_length=100), page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), _: CurrentUser = Depends(require_permission("aud", "view")), db: AsyncSession = Depends(get_db)):
    """Before and after of every change (NFR-19). Personal values are masked when they are written."""
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    if q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(AuditLog.entity_type.ilike(like) | AuditLog.entity_id.ilike(like) | AuditLog.action.ilike(like))
    rows, total, page, page_size = await paginate(db, stmt, page, page_size)
    return ok([{"id": str(r.id), "user_id": str(r.user_id) if r.user_id else None, "role_code": r.role_code, "client_ip": r.client_ip, "endpoint": r.endpoint, "action": r.action, "entity_type": r.entity_type, "entity_id": r.entity_id,
                "old_values": r.old_values, "new_values": r.new_values, "created_at": as_utc(r.created_at).isoformat()} for r in rows], page=page, page_size=page_size, total=total)


@router.get("/login-history")
async def list_login_history(page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), _: CurrentUser = Depends(require_permission("iam", "manage")), db: AsyncSession = Depends(get_db)):
    rows, total, page, page_size = await paginate(db, select(LoginHistory).order_by(LoginHistory.created_at.desc()), page, page_size)
    return ok([{"id": str(i.id), "username_attempted": i.username_attempted, "ip_address": i.ip_address, "success": i.success, "failure_reason": i.failure_reason, "created_at": as_utc(i.created_at).isoformat()} for i in rows],
              page=page, page_size=page_size, total=total)

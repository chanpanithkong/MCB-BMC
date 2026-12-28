"""Settings > Messaging: staff alerts by Telegram, webhook, SMS and email."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, require_permission
from app.core.exceptions import not_found, unprocessable
from app.models.messaging import MessageChannel, MessageDelivery
from app.schemas.common import ok
from app.services import messaging
from app.services.common import paginate, record_audit_log

router = APIRouter(prefix="/settings", tags=["Settings & Administration"])
MANAGE = require_permission("settings", "update")


class ChannelIn(BaseModel):
    enabled: bool = False
    config: Dict[str, Any] = Field(default_factory=dict)
    categories: List[str] = Field(default_factory=lambda: list(messaging.DEFAULT_CATEGORIES))
    secret: Optional[str] = Field(default=None, max_length=1000)


async def _channel(db: AsyncSession, kind: str) -> MessageChannel | None:
    if kind not in messaging.KINDS:
        raise not_found("Message channel")
    return (await db.execute(select(MessageChannel).where(MessageChannel.kind == kind))).scalar_one_or_none()


def _delivery(m: MessageDelivery) -> Dict[str, Any]:
    return {
        "id": str(m.id), "kind": m.kind, "recipient": m.recipient, "category": m.category, "subject": m.subject, "status": m.status,
        "attempts": m.attempts, "error": m.error, "created_at": m.created_at.isoformat(), "sent_at": m.sent_at.isoformat() if m.sent_at else None,
    }


async def _audit(db: AsyncSession, request: Request, user: CurrentUser, action: str, kind: str, old=None, new=None) -> None:
    await record_audit_log(db, user_id=user.id, role_code=user.role_code, client_ip=get_client_ip(request), endpoint=str(request.url.path),
                           action=action, entity_type="MessageChannel", entity_id=kind, old_values=old, new_values=new)


@router.get("/message-channels")
async def list_channels(_: CurrentUser = Depends(MANAGE), db: AsyncSession = Depends(get_db)):
    saved = {c.kind: c for c in (await db.execute(select(MessageChannel))).scalars()}
    return ok({
        "sending_allowed": get_settings().MESSAGING_ENABLED,
        "categories": [{"key": k, "label": v} for k, v in messaging.CATEGORIES.items()],
        "channels": [messaging.describe(k, saved.get(k)) for k in messaging.KINDS],
    })


@router.put("/message-channels/{kind}")
async def save_channel(kind: str, payload: ChannelIn, request: Request, user: CurrentUser = Depends(MANAGE), db: AsyncSession = Depends(get_db)):
    channel = await _channel(db, kind)
    old = messaging.describe(kind, channel)
    if channel is None:
        channel = MessageChannel(kind=kind, enabled=False, config={}, categories=[], created_by=user.id)
        db.add(channel)
    messaging.apply_settings(channel, payload.model_dump(), datetime.now(timezone.utc))
    new = messaging.describe(kind, channel)
    # The key itself is never written to the audit log, only that it changed.
    await _audit(db, request, user, "UPDATE", kind, old=old, new=new | {"secret_changed": bool(payload.secret)})
    await db.commit()
    return ok(new)


@router.post("/message-channels/{kind}/test")
async def test_channel(kind: str, request: Request, user: CurrentUser = Depends(MANAGE), db: AsyncSession = Depends(get_db)):
    """Sends a short message with the saved settings to every recipient and reports each outcome."""
    channel = await _channel(db, kind)
    if channel is None:
        raise unprocessable("CHANNEL_NOT_SAVED", "Save the settings first.", "សូមរក្សាទុកការកំណត់ជាមុនសិន។")
    await _audit(db, request, user, "TEST", kind)
    return ok([_delivery(m) for m in await messaging.send_test(db, channel, user.id)])


@router.get("/message-deliveries")
async def list_deliveries(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), _: CurrentUser = Depends(MANAGE), db: AsyncSession = Depends(get_db)):
    rows, total, page, page_size = await paginate(db, select(MessageDelivery).order_by(MessageDelivery.created_at.desc()), page, page_size)
    return ok([_delivery(m) for m in rows], page=page, page_size=page_size, total=total)

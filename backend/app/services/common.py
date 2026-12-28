"""Helpers shared by all modules: settings of the authority, audit trail with its chained events, paging and sorting."""
import hashlib
import json
import uuid
from contextvars import ContextVar
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, Iterable, Iterator, Optional

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import AuditLog, SystemSetting, Tenant
from app.models.base import as_utc, utc_now
from app.models.oversight import Event

request_id: ContextVar[str] = ContextVar("request_id", default="")

# Never written to the audit trail or an event (SEC-24, SEC-31, FR-111)
SENSITIVE = {"password", "password_hash", "mfa_secret", "nid", "national_id", "dob", "phone", "display_name", "search_aliases", "family_kh", "given_kh",
             "family_en", "given_en", "correction", "longest_name", "longest_address", "nid_ciphertext", "nid_match_key", "spelling", "house_no", "payload", "file_name", "secret", "requester_evidence", "recipient_ref"}


async def get_system_settings(db: AsyncSession) -> SystemSetting:
    tenant_id = db.info.get("tenant_id") or await home_tenant_id(db)
    setting = (await db.execute(select(SystemSetting).where(SystemSetting.tenant_id == tenant_id))).scalar_one_or_none()
    if setting is None:
        setting = SystemSetting(tenant_id=tenant_id)
        db.add(setting)
        await db.flush()
    return setting


async def home_tenant_id(db: AsyncSession) -> Optional[uuid.UUID]:
    """The authority of this installation that was registered first. Alerts about the installation itself go there."""
    return await db.scalar(select(Tenant.id).order_by(Tenant.created_at).limit(1))


def json_safe(val: Any) -> Any:
    if isinstance(val, dict):
        return {str(k): ("***" if k in SENSITIVE and v not in (None, "") else json_safe(v)) for k, v in val.items()}
    if isinstance(val, (list, tuple, set)):
        return [json_safe(v) for v in val]
    if isinstance(val, datetime):
        return as_utc(val).isoformat()
    if isinstance(val, (Decimal, uuid.UUID, date)):
        return str(val)
    return val


# ─── Events (M12): one chain per authority ─────────────────────────────────
def event_digest(e: Event) -> str:
    body = [str(e.tenant_id), e.seq_no, str(e.request_ref), e.actor_ref, e.event_type, e.object_ref, as_utc(e.occurred_at).isoformat(), e.details, e.previous_digest]
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


async def emit_event(db: AsyncSession, event_type: str, object_ref: str, actor_ref: str = "system", details: Optional[dict] = None, once: bool = False) -> Event:
    """`once`: a retry finds the event of the first success instead of writing a second one (BR-AUD-01)."""
    tenant_id = db.info.get("tenant_id") or await home_tenant_id(db)
    if db.get_bind().dialect.name == "postgresql":
        await db.execute(text("select pg_advisory_xact_lock(hashtext(:k))"), {"k": f"events:{tenant_id}"})
    key = f"{event_type}:{object_ref}" if once else None
    if key:
        earlier = (await db.execute(select(Event).where(Event.tenant_id == tenant_id, Event.once_key == key))).scalar_one_or_none()
        if earlier:
            return earlier
    last = (await db.execute(select(Event).where(Event.tenant_id == tenant_id).order_by(Event.seq_no.desc()).limit(1))).scalar_one_or_none()
    try:
        ref = uuid.UUID(request_id.get())
    except ValueError:
        ref = uuid.uuid4()
    event = Event(tenant_id=tenant_id, seq_no=(last.seq_no + 1 if last else 1), request_ref=ref, actor_ref=actor_ref, event_type=event_type, object_ref=object_ref,
                  occurred_at=utc_now(), details=json_safe(details or {}), once_key=key, previous_digest=last.digest if last else "")
    event.digest = event_digest(event)
    db.add(event)
    await db.flush()
    return event


async def record_audit_log(
    db: AsyncSession, *, user_id: Optional[uuid.UUID], role_code: Optional[str], client_ip: Optional[str], endpoint: Optional[str], action: str,
    entity_type: str, entity_id: Optional[str], old_values: Optional[Dict[str, Any]] = None, new_values: Optional[Dict[str, Any]] = None,
    reason: Optional[str] = None, actor_ref: str = "system",
) -> AuditLog:
    """Before and after of every write (NFR-19), plus one chained event without the values."""
    entry = AuditLog(tenant_id=db.info.get("tenant_id") or await home_tenant_id(db), user_id=user_id, role_code=role_code, client_ip=client_ip, endpoint=endpoint, action=action,
                     entity_type=entity_type, entity_id=entity_id, old_values=json_safe(old_values), new_values=json_safe(new_values), reason=reason)
    db.add(entry)
    await db.flush()
    await emit_event(db, f"{entity_type}.{action}".lower(), f"{entity_type}:{entity_id}", actor_ref)
    return entry


# ─── Lists ─────────────────────────────────────────────────────────────────
def in_parts(ids: Iterable[Any], size: int = 5000) -> Iterator[list[Any]]:
    """Split a long id list for `column.in_(...)`. PostgreSQL refuses more than 32,767 values in one statement."""
    items = list(ids)
    for at in range(0, len(items), size):
        yield items[at:at + size]


async def paginate(db: AsyncSession, stmt, page: int = 1, page_size: int = 25, max_page_size: int = 100):
    page, page_size = max(1, page), max(1, min(page_size, max_page_size))
    total = await db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return rows, int(total), page, page_size

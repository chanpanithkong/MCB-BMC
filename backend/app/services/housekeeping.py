"""Regular work without a person: one pass per authority, each job safe to repeat."""
import logging
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select

from app.api.v1.notifications import notify
from app.core import tenancy
from app.models.auth import Grant, IdempotencyKey, Notification, RefreshToken, UserSession
from app.models.base import as_utc, utc_now
from app.models.licensing import Evidence
from app.models.privacy import PrivacyCase
from app.resources.operations import check_data_regions
from app.resources.oversight import check_chain, schedule_disposals
from app.resources.privacy import reapply_erasures
from app.resources.reporting import expire_exports
from app.resources.review import queue_waiting
from app.services import attachments
from app.services.backups import check_backups
from app.services.common import emit_event
from app.services.storage_service import delete_object, load_object
from app.services.writer import renew_lease

logger = logging.getLogger("app.worker")
_daily: dict = {}


async def _remind(db, now: datetime) -> None:
    """Two reminders, each once: a privacy case that ends within two days, and grants that end within a week."""
    async def once(title: str, message: str, **kw) -> None:
        if not await db.scalar(select(func.count(Notification.id)).where(Notification.title == title)):
            await notify(db, title=title, message=message, **kw)

    for case in (await db.execute(select(PrivacyCase).where(PrivacyCase.state.not_in(["DELIVERED", "CLOSED"]), PrivacyCase.deadline_at < now + timedelta(days=2)))).scalars():
        await once(f"Privacy case {str(case.id)[:8]} is due", f"Answer until {as_utc(case.deadline_at):%Y-%m-%d %H:%M} UTC.", severity="WARNING", href="/privacy-cases", role_code="PRIVACY_OFFICER", category="privacy")
    ending = await db.scalar(select(func.count(Grant.id)).where(Grant.state == "ACTIVE", Grant.expires_on.between(now.date(), now.date() + timedelta(days=7))))
    if ending:
        week = now.date().isocalendar()
        await once(f"Grants end soon ({week.year}-W{week.week:02d})", f"{ending} grants end within a week.", severity="WARNING", href="/grants", role_code="ADMINISTRATOR", category="system")


async def scan_waiting_files(db) -> int:
    """Files that came in while the malware scanner did not answer."""
    done = 0
    for row in (await db.execute(select(Evidence).where(Evidence.scan_result == attachments.NOT_SCANNED, Evidence.state == "DRAFT").order_by(Evidence.created_at).limit(20))).scalars().all():
        data = await load_object(row.object_key, row.storage)
        if data is None:
            continue
        result, note = await attachments.scan(data)
        if result == attachments.NOT_SCANNED:
            break
        row.scan_result, done = result, done + 1
        if result == attachments.INFECTED:
            await delete_object(row.object_key, row.storage)
            row.object_key, row.state, row.reject_reason = "", "REJECTED", f"Malware: {note}"
            await notify(db, title="A file with malware was refused", message=f"{note} · #{str(row.application_id)[:8]}", severity="WARNING", role_code="OPERATIONS_LEAD", category="incident")
        await emit_event(db, "evidence.scanned", f"evidence:{row.id}", "system", {"scan_result": result})
    return done


async def housekeeping(now: datetime | None = None) -> None:
    now = now or utc_now()
    tenants = await tenancy.all_tenant_ids()
    for at, tenant_id in enumerate(tenants):
        try:
            async with tenancy.tenant_session(tenant_id) as db:
                await renew_lease(db)
                await db.commit()
                await _remind(db, now)
                await scan_waiting_files(db)
                await queue_waiting(db)
                await expire_exports(db, now)
                if at == 0:
                    await check_backups(db, now)       # alerts about the installation go to its first authority
                if _daily.get(tenant_id) != now.date():
                    await check_data_regions(db)
                    await schedule_disposals(db)
                    broken = await check_chain(db)
                    if broken:
                        await notify(db, title="The event chain is broken", message=f"First difference at event {broken}.", severity="CRITICAL", href="/events", role_code="AUDITOR", category="incident")
                    await db.execute(delete(IdempotencyKey).where(IdempotencyKey.created_at < now - timedelta(days=1)).execution_options(synchronize_session=False))
                    await db.execute(delete(RefreshToken).where(RefreshToken.session_id.in_(select(UserSession.id).where(UserSession.valid_until < now))).execution_options(synchronize_session=False))
                    _daily[tenant_id] = now.date()
                await db.commit()
        except Exception as exc:
            logger.warning("Housekeeping of %s failed: %s", tenant_id, type(exc).__name__, exc_info=exc)


async def before_opening() -> None:
    """At every start, so also after a restore: what was erased stays erased (FR-150)."""
    for tenant_id in await tenancy.all_tenant_ids():
        async with tenancy.tenant_session(tenant_id) as db:
            await reapply_erasures(db, tenant_id)
            await db.commit()

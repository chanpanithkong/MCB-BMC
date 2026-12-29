"""Which site may write, and licence numbers that never repeat (SRS 16.7, FR-155 to FR-157). M07 issues through `reserve_number`."""
import uuid
from datetime import timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.auth import Tenant
from app.models.base import as_utc, utc_now
from app.models.licensing import NumberSeries
from app.models.operations import ServiceSite

LEASE = timedelta(minutes=15)


def unavailable(reason: str) -> AppException:
    return AppException(503, "WRITER_UNAVAILABLE", f"No licence can be issued now: {reason}. No number was used.", "ឥឡូវនេះមិនអាចចេញអាជ្ញាបណ្ណបានទេ។ គ្មានលេខណាមួយត្រូវបានប្រើទេ។")


async def writer_problem(db: AsyncSession) -> Optional[str]:
    """None when this installation can prove that it alone writes for the authority."""
    tenant = (await db.execute(select(Tenant).where(Tenant.id == db.info["tenant_id"]).execution_options(populate_existing=True))).scalar_one()
    if tenant.read_only:
        return "the authority is read-only until its recovery is reconciled"
    sites = (await db.execute(select(ServiceSite).execution_options(populate_existing=True))).scalars().all()
    if not sites:
        return None          # one installation, nothing to agree on
    region = get_settings().SERVICE_REGION
    if not region:
        return "service sites are registered, but SERVICE_REGION is empty in the .env file of this installation"
    owners = [s for s in sites if s.site_role == "PRIMARY" and s.state == "ACTIVE"]
    if len(owners) != 1 or owners[0].region_code != region or owners[0].fence_epoch < max(s.fence_epoch for s in sites):
        return "this site cannot prove that it is the only writer"
    if owners[0].writer_lease_until is None or as_utc(owners[0].writer_lease_until) <= utc_now():
        return "the writer lease of this site has run out"
    return None


async def assert_writer(db: AsyncSession) -> None:
    problem = await writer_problem(db)
    if problem:
        raise unavailable(problem)


async def reserve_number(db: AsyncSession, series_id: uuid.UUID) -> int:
    """The next number, in the transaction of the caller. If that fails or is refused, no number is used."""
    await assert_writer(db)
    series = (await db.execute(select(NumberSeries).where(NumberSeries.id == series_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    series.last_value += 1
    await db.flush()
    return series.last_value


async def renew_lease(db: AsyncSession) -> bool:
    """Housekeeping of the primary site. A fenced site never gets its lease back by itself."""
    region = get_settings().SERVICE_REGION
    sites = (await db.execute(select(ServiceSite).with_for_update())).scalars().all()
    own = next((s for s in sites if region and s.region_code == region and s.site_role == "PRIMARY" and s.state == "ACTIVE"), None)
    if own is None or own.fence_epoch < max(s.fence_epoch for s in sites):
        return False
    own.writer_lease_until, own.health_at = utc_now() + LEASE, utc_now()
    return True

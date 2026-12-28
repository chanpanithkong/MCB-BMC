"""The sample year loader. Modules add their own checks here, e.g. that stock and money add up after loading."""
from datetime import date, datetime, timedelta, timezone
import pytest
from sqlalchemy import func, select

from app.core.database import AsyncSessionLocal
from app.models.auth import DocumentSequence, Notification
from app.services import demo_year
from app.services.common import next_document_number

KIND = "SampleTest"


def _writer(year: demo_year.SampleYear, day: date) -> None:
    for _ in range(max(1, round(3 * year.growth(day)))):
        year.add(Notification, year.at(day, year.pick({9: 1, 15: 3})), year.users["admin"], title=year.number("SMP", day), message="", entity_type=KIND)


@pytest.mark.asyncio
async def test_sample_year(monkeypatch):
    async with AsyncSessionLocal() as db:
        monkeypatch.setattr(demo_year, "WRITERS", [])
        with pytest.raises(demo_year.SampleYearError):
            await demo_year.sample_period(db)

        monkeypatch.setattr(demo_year, "WRITERS", [_writer])
        monkeypatch.setattr(demo_year, "FIRST_DOCUMENTS", [Notification.created_at])
        db.add(Notification(title="Real", message="", created_at=datetime.now(timezone.utc) - timedelta(days=10)))
        await next_document_number(db, "SMP")
        first, last, zone = await demo_year.sample_period(db)
        assert (last - first).days == 364 and last == (datetime.now(zone) - timedelta(days=11)).date(), "ends the day before the first real record"

        written = await demo_year.build_year(db)
        rows = (await db.execute(select(Notification).where(Notification.entity_type == KIND))).scalars().all()
        assert written == {"notifications": len(rows)} and len(rows) > 700
        assert len({n.title for n in rows}) == len(rows), "every number is used once"
        assert all(n.category == "general" and n.is_read is False for n in rows), "defaults of the model are kept"
        this_year = (await db.execute(select(DocumentSequence).where(DocumentSequence.doc_type == "SMP", DocumentSequence.year == datetime.now(timezone.utc).year))).scalar_one()
        assert await next_document_number(db, "SMP") == f"SMP-{this_year.year}-{this_year.last_number:05d}"
        with pytest.raises(demo_year.SampleYearError):
            await demo_year.build_year(db)
        await db.rollback()
        assert (await db.execute(select(func.count(Notification.id)).where(Notification.entity_type == KIND))).scalar() == 0

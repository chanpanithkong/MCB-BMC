"""One year of sample records, so that dashboards, lists and reports have something to show.

    python -m app.services.demo_year              # show what would be loaded, change nothing
    python -m app.services.demo_year --load       # load it (one transaction, only once per database)

Each module adds a writer to WRITERS: a function that is called once for every day, oldest first, and adds that day's
records with `year.add(...)`. See references/sample-year.md of the skill for the rules and a worked example.
"""
import argparse
import asyncio
from collections import defaultdict
from collections.abc import Callable
from datetime import date, datetime, time, timedelta, timezone
import random
from typing import Any
import uuid
from zoneinfo import ZoneInfo

from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, Base
from app.models.auth import AuditLog, Branch, DocumentSequence, User
from app.services.common import get_system_settings

MARKER = "SAMPLE_YEAR"


class SampleYearError(RuntimeError):
    """The sample year cannot be loaded into this database."""


class SampleYear:
    """What a writer works with. The same seed gives the same choices, so a loaded year can be reproduced."""

    def __init__(self, db: AsyncSession, first: date, last: date, zone: ZoneInfo, seed: int) -> None:
        self.db, self.first, self.last, self.zone = db, first, last, zone
        self.rng = random.Random(seed)
        self.users: dict[str, User] = {}            # by username
        self.branches: dict[str, Branch] = {}       # by code
        self.memory: dict[str, Any] = {}            # stock on hand, open documents: whatever a writer carries from day to day
        self.written: dict[str, int] = defaultdict(int)
        self._waiting: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._sequences: dict[tuple[str, int], DocumentSequence] = {}

    def growth(self, day: date, start: float = 1.0, end: float = 1.4) -> float:
        """A business that grows over the year, with small ups and downs from day to day."""
        done = (day - self.first).days / max(1, (self.last - self.first).days)
        return (start + (end - start) * done) * self.rng.uniform(0.85, 1.15)

    def at(self, day: date, hour: int, minute: int | None = None) -> datetime:
        """A moment on the local clock of the business, returned in UTC as the database keeps it."""
        minute = self.rng.randrange(60) if minute is None else minute
        return datetime.combine(day, time(hour, minute, self.rng.randrange(60)), self.zone).astimezone(timezone.utc)

    def pick(self, weights: dict[Any, float]) -> Any:
        return self.rng.choices(list(weights), weights=list(weights.values()))[0]

    def number(self, doc_type: str, day: date, prefix: str | None = None, with_year: bool = True, pad: int = 5) -> str:
        """The same numbers as next_document_number(); its counters move on, so later documents stay unique."""
        key = (doc_type, day.year if with_year else 0)
        if key not in self._sequences:
            self._sequences[key] = DocumentSequence(doc_type=doc_type, year=key[1], last_number=0)
            self.db.add(self._sequences[key])
        seq = self._sequences[key]
        seq.last_number += 1
        return f"{prefix or doc_type}-{day.year}-{seq.last_number:0{pad}d}" if with_year else f"{prefix or doc_type}-{seq.last_number:0{pad}d}"

    def add(self, model: Any, at: datetime, by: User | None = None, **values: Any) -> dict[str, Any]:
        """Queue one row with the defaults of its model. The row is a dict; it can still be changed until the month is written."""
        columns = model.__table__.columns
        unknown = values.keys() - columns.keys()
        if unknown:
            raise TypeError(f"{model.__tablename__} has no column {sorted(unknown)}")
        row: dict[str, Any] = {}
        for c in columns:
            if c.name in values:
                row[c.name] = values[c.name]
            elif c.name in ("created_at", "updated_at"):
                row[c.name] = at
            elif c.name == "id":
                row[c.name] = uuid.UUID(int=self.rng.getrandbits(128), version=4)
            elif c.name == "created_by":
                row[c.name] = by.id if by else None
            elif c.default is not None:
                row[c.name] = c.default.arg(None) if c.default.is_callable else c.default.arg
            else:
                row[c.name] = None
        self._waiting[model.__tablename__].append(row)
        return row

    async def write(self) -> None:
        """Insert the queued rows, parents before children, in batches."""
        for table in Base.metadata.sorted_tables:
            rows = self._waiting.pop(table.name, [])
            for start in range(0, len(rows), 1000):
                await self.db.execute(insert(table), rows[start:start + 1000])
            self.written[table.name] += len(rows)

    async def load(self) -> None:
        self.users = {u.username: u for u in (await self.db.execute(select(User))).scalars()}
        self.branches = {b.code: b for b in (await self.db.execute(select(Branch))).scalars()}
        self._sequences = {(s.doc_type, s.year): s for s in (await self.db.execute(select(DocumentSequence))).scalars()}


Writer = Callable[[SampleYear, date], None]

WRITERS: list[Writer] = [
    # __SAMPLE_WRITERS__
]
# Columns that date the real documents, e.g. [Invoice.issue_date]. The sample year ends the day before the first of them.
FIRST_DOCUMENTS: list[Any] = [
    # __SAMPLE_FIRST_DOCUMENTS__
]


async def sample_period(db: AsyncSession, days: int = 365) -> tuple[date, date, ZoneInfo]:
    if (await db.execute(select(AuditLog.id).where(AuditLog.action == MARKER).limit(1))).first():
        raise SampleYearError("The sample year is already in this database.")
    if not WRITERS:
        raise SampleYearError("No module has added a writer to WRITERS yet.")
    zone = ZoneInfo((await get_system_settings(db)).timezone)
    end = datetime.now(zone).date()
    for column in FIRST_DOCUMENTS:
        first = (await db.execute(select(func.min(column)))).scalar()
        if isinstance(first, datetime):
            first = (first if first.tzinfo else first.replace(tzinfo=timezone.utc)).astimezone(zone).date()
        end = min(end, first or end)
    last = end - timedelta(days=1)
    return last - timedelta(days=days - 1), last, zone


async def build_year(db: AsyncSession, days: int = 365, seed: int = 2026, progress: Callable[[str], None] = lambda text: None) -> dict[str, int]:
    """Create the records in the caller's transaction and return the number of rows per table."""
    first, last, zone = await sample_period(db, days)
    year = SampleYear(db, first, last, zone, seed)
    await year.load()
    for n in range((last - first).days + 1):
        day = first + timedelta(days=n)
        for writer in WRITERS:
            writer(year, day)
        if (day + timedelta(days=1)).day == 1 or day == last:
            await year.write()
            progress(f"{day:%B %Y}: {sum(year.written.values()):,} records so far")
    db.add(AuditLog(action=MARKER, entity_type="SampleYear", entity_id=f"{first}..{last}"))
    await db.flush()
    return {table: count for table, count in year.written.items() if count}


async def _main() -> None:
    parser = argparse.ArgumentParser(description="Load one year of sample records.")
    parser.add_argument("--load", action="store_true", help="write the records; without it nothing changes")
    parser.add_argument("--days", type=int, default=365)
    args = parser.parse_args()
    async with AsyncSessionLocal() as db:
        try:
            first, last, _ = await sample_period(db, args.days)
            print(f"Database {get_settings().DATABASE_URL.rsplit('@', 1)[-1]}: sample records from {first} to {last}.")
            if not args.load:
                print("Nothing was changed. Make a backup, then add --load to write them.")
                return
            written = await build_year(db, args.days, progress=lambda text: print(text, flush=True))
        except SampleYearError as exc:
            raise SystemExit(str(exc)) from exc
        await db.commit()
    for table, count in written.items():
        print(f"{table}: {count:,}")


if __name__ == "__main__":
    asyncio.run(_main())

"""Figures over a chosen period: today by hour, 7 or 30 days by day, 12 months by month.

    report = await period_report(
        db, period="30d", timezone_name=settings.timezone, stamp=Invoice.issued_at,
        measures={"revenue": func.sum(Invoice.total_usd)}, where=[Invoice.status != "CANCELLED"],
    )

The database adds the rows up by hour, so a year of transactions never travels to Python. Periods with no
rows are returned as zero. The last point is the period still running.
"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Literal, Sequence
from zoneinfo import ZoneInfo

from sqlalchemy import func, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

Period = Literal["today", "7d", "30d", "12m"]


def _months_back(day: datetime, months: int) -> datetime:
    at = day.year * 12 + day.month - 1 - months
    return day.replace(year=at // 12, month=at % 12 + 1, day=1)


def _utc(local: datetime) -> datetime:
    return local.astimezone(timezone.utc)


async def period_report(
    db: AsyncSession, *, period: Period, timezone_name: str, stamp: Any, measures: dict[str, Any], where: Sequence[Any] = (), now: datetime | None = None,
) -> dict[str, Any]:
    """`measures` are SQL aggregates; the first one is the main figure that is compared with the period before."""
    zone = ZoneInfo(timezone_name)
    local_now = (now or datetime.now(timezone.utc)).astimezone(zone)
    today = local_now.replace(hour=0, minute=0, second=0, microsecond=0)

    if period == "today":
        keys = [today.replace(hour=h) for h in range(local_now.hour + 1)]
    elif period == "12m":
        keys = [_months_back(today, m) for m in range(11, -1, -1)]
    else:
        days = 7 if period == "7d" else 30
        keys = [today - timedelta(days=d) for d in range(days - 1, -1, -1)]

    # One row per hour in UTC; whole-hour time zones (Cambodia: UTC+7) then fall exactly into local days.
    if db.get_bind().dialect.name == "sqlite":
        hour = func.strftime("%Y-%m-%d %H", stamp)
    else:
        hour = func.to_char(func.timezone(literal_column("'UTC'"), stamp), literal_column("'YYYY-MM-DD HH24'"))
    hour = hour.label("hour")
    stmt = select(hour, *measures.values()).where(*where, stamp >= _utc(keys[0]), stamp <= _utc(local_now)).group_by(hour)
    sums = {k: {name: Decimal("0") for name in measures} for k in keys}
    for row in (await db.execute(stmt)).all():
        at = datetime.strptime(row[0], "%Y-%m-%d %H").replace(tzinfo=timezone.utc).astimezone(zone)
        if period == "today":
            key = at.replace(minute=0)
        elif period == "12m":
            key = at.replace(day=1, hour=0, minute=0)
        else:
            key = at.replace(hour=0, minute=0)
        if key in sums:
            for name, value in zip(measures, row[1:]):
                sums[key][name] += Decimal(str(value or 0))
    totals = {name: sum((s[name] for s in sums.values()), Decimal("0")) for name in measures}

    if period == "today":  # start one hour before the first record, not at midnight
        first = next((i for i, k in enumerate(keys) if any(sums[k].values())), len(keys) - 1)
        keys = keys[max(0, first - 1):]
    series = [
        {"date": k.date().isoformat(), **({"hour": k.strftime("%H:%M")} if period == "today" else {}), **{n: float(v) for n, v in sums[k].items()}}
        for k in keys
    ]
    return {
        "period": period,
        "series": series,
        "totals": {n: float(v) for n, v in totals.items()},
        "change_pct": await _change(db, period, keys, today, local_now, stamp, next(iter(measures.values())), where),
    }


async def _change(db: AsyncSession, period: Period, keys: list[datetime], today: datetime, now: datetime, stamp: Any, measure: Any, where: Sequence[Any]) -> float | None:
    """Like with like: today against yesterday up to this time, otherwise complete days or months against the ones before."""
    if period == "today":
        start, end = today, now
        before_start, before_end = today - timedelta(days=1), now - timedelta(days=1)
    elif period == "12m":
        start, end = keys[0], keys[-1]
        before_start, before_end = _months_back(start, 11), start
    else:
        start, end = keys[0], today
        before_start, before_end = start - (end - start), start

    oldest = (await db.execute(select(func.min(stamp)).where(*where))).scalar()
    if oldest is None:
        return None
    oldest = oldest if oldest.tzinfo else oldest.replace(tzinfo=timezone.utc)
    if period != "today" and oldest >= _utc(before_start) + timedelta(days=1):
        return None  # the records do not reach back far enough for a fair comparison

    async def total(a: datetime, b: datetime) -> Decimal:
        value = (await db.execute(select(measure).where(*where, stamp >= _utc(a), stamp < _utc(b)))).scalar()
        return Decimal(str(value or 0))

    before = await total(before_start, before_end)
    if before <= 0:
        return None
    return round(float((await total(start, end) / before - 1) * 100), 1)

"""Dashboard periods: today by hour, 7 and 30 days by day, 12 months by month."""
from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy import func

from app.core import tenancy
from app.models.auth import AuditLog
from app.services.common import in_parts
from app.services.periods import period_report
from tests.conftest import home_id, login_as

NOW = datetime(2030, 3, 15, 5, 30, tzinfo=timezone.utc)  # 12:30 in Phnom Penh
KIND = "PeriodTest"


async def _report(db, period):
    return await period_report(db, period=period, timezone_name="Asia/Phnom_Penh", stamp=AuditLog.created_at,
                               measures={"actions": func.count(AuditLog.id)}, where=[AuditLog.entity_type == KIND], now=NOW)


@pytest.mark.asyncio
async def test_period_report():
    async with tenancy.tenant_session(await home_id()) as db:
        def add(at):
            db.add(AuditLog(action="X", entity_type=KIND, created_at=at))
        add(NOW - timedelta(hours=3)); add(NOW - timedelta(hours=1)); add(NOW - timedelta(hours=1))
        add(NOW - timedelta(days=1, hours=1))                    # yesterday, before this time
        add(NOW - timedelta(days=1) + timedelta(hours=2))        # yesterday, later than this time
        add(datetime(2030, 3, 13, 18, 0, tzinfo=timezone.utc))   # 14 March 01:00 in Phnom Penh
        for days in range(10, 60):
            add(NOW - timedelta(days=days))
        await db.flush()

        today = await _report(db, "today")
        assert [p["hour"] for p in today["series"]] == ["08:00", "09:00", "10:00", "11:00", "12:00"]
        assert [p["actions"] for p in today["series"]] == [0, 1, 0, 2, 0]
        assert today["totals"] == {"actions": 3} and today["change_pct"] == 50.0

        week = await _report(db, "7d")
        assert len(week["series"]) == 7 and week["series"][-2] == {"date": "2030-03-14", "actions": 3.0}
        month = await _report(db, "30d")
        assert len(month["series"]) == 30 and month["totals"]["actions"] == 6 + 20 and month["change_pct"] is not None
        year = await _report(db, "12m")
        assert [year["series"][0]["date"], year["series"][-1]["date"]] == ["2029-04-01", "2030-03-01"]
        assert year["totals"]["actions"] == 56 and year["change_pct"] is None, "no earlier year to compare with"
        await db.rollback()


@pytest.mark.asyncio
async def test_dashboard_accepts_every_period(client):
    h = {"Authorization": f"Bearer {await login_as(client, 'admin', 'Admin@2026!')}"}
    for period in ("today", "7d", "30d", "12m"):
        data = (await client.get(f"/api/v1/dashboard/summary?period={period}", headers=h)).json()["data"]
        assert data["performance"]["period"] == period and data["performance"]["series"]
    assert (await client.get("/api/v1/dashboard/summary?period=9y", headers=h)).status_code == 422


def test_long_id_lists_are_split():
    parts = list(in_parts(range(12001)))
    assert [len(p) for p in parts] == [5000, 5000, 2001]

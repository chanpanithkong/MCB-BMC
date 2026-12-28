"""The alarm about backups. ops/backup.sh tests itself: docker compose exec pg_backup sh /ops/backup.sh test"""
from datetime import datetime, timedelta, timezone
import json

import pytest
from sqlalchemy import func, select

from app.core import tenancy
from app.core.config import get_settings
from app.models.auth import Notification
from app.services import backups
from tests.conftest import home_id

NOW = datetime(2030, 1, 2, 8, 0, tzinfo=timezone.utc)


def report(folder, **values):
    (folder / "status.json").write_text(json.dumps(values), encoding="utf-8")


def ago(minutes):
    return (NOW - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_what_counts_as_a_problem(tmp_path, monkeypatch):
    assert backups.backup_alert(NOW) == ""  # no folder: local development
    monkeypatch.setattr(get_settings(), "BACKUP_DIR", str(tmp_path))
    assert "last hour" in backups.backup_alert(NOW)
    report(tmp_path, last_ok_at=ago(10))
    assert backups.backup_alert(NOW) == ""
    report(tmp_path, last_ok_at=ago(10), test_error="The practice restore failed.")
    assert backups.backup_alert(NOW) == "The practice restore failed."
    report(tmp_path, last_ok_at=ago(61), error="The disk is almost full.")
    assert backups.backup_alert(NOW) == "The disk is almost full."
    monkeypatch.setattr(backups, "_started", NOW - timedelta(minutes=5))
    report(tmp_path)
    assert backups.backup_alert(NOW) == ""  # just started


@pytest.mark.asyncio
async def test_staff_hear_about_it_once_a_day(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "BACKUP_DIR", str(tmp_path))
    async with tenancy.tenant_session(await home_id()) as db:
        for hours in (0, 1, 24):
            await backups.check_backups(db, NOW + timedelta(hours=hours))
        assert await db.scalar(select(func.count()).select_from(Notification).where(Notification.title.like("Backups need attention (2030-%"))) == 2

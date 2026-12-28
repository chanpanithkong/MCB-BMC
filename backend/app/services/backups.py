"""Reads what ops/backup.sh reports about the backups. The backups themselves run in the pg_backup container."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.notifications import notify
from app.core.config import get_settings
from app.models.auth import Notification

STALE_AFTER = timedelta(minutes=60)
_started = datetime.now(timezone.utc)


def _time(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def backup_status(now: datetime | None = None) -> dict[str, Any]:
    """`online` means that a good backup was made within the last hour. `problem` says in one sentence what is wrong."""
    now = now or datetime.now(timezone.utc)
    try:
        report = json.loads((Path(get_settings().BACKUP_DIR) / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        report = {}
    last = _time(report.get("last_ok_at"))
    fresh = last is not None and now - last <= STALE_AFTER
    problem = ""
    if not fresh:
        problem = report.get("error") or "No backup was made in the last hour."
    elif report.get("test_error"):
        problem = report["test_error"]
    elif report.get("copy_error"):
        problem = report["copy_error"]
    return {"online": fresh, "problem": problem, "last_ok_at": report.get("last_ok_at") or None}


def backup_alert(now: datetime) -> str:
    """The problem staff must hear about, or nothing. A start of the system gets an hour to make its first backup."""
    if not get_settings().BACKUP_DIR or not Path(get_settings().BACKUP_DIR).is_dir():
        return ""
    status = backup_status(now)
    if not status["online"] and status["last_ok_at"] is None and now - _started <= STALE_AFTER:
        return ""
    return status["problem"]


async def check_backups(db: AsyncSession, now: datetime) -> None:
    """Tells the staff once a day until it is fixed: backups stopped, cannot be restored, or are not copied."""
    problem = backup_alert(now)
    title = f"Backups need attention ({now.date().isoformat()})"
    if problem and not await db.scalar(select(Notification.id).where(Notification.title == title).limit(1)):
        await notify(db, title=title, message=problem, severity="CRITICAL", href="/settings", category="system")
        await db.commit()

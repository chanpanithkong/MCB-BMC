from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.models.auth import AuditLog, User
from app.schemas.common import ok
from app.services.common import get_system_settings
from app.services.periods import Period, period_report

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
async def dashboard_summary(
    period: Period = "30d",
    current_user: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
):
    """Role-scoped KPI cards. Replace/extend `kpis` with the SRS Dashboard module KPIs (M01).

    `performance` is the area chart. The template counts recorded activity; replace `stamp` and `measures` with the main
    figure of the SRS, e.g. stamp=Invoice.issued_at, measures={"revenue": ..., "cost": ...}. Leave out cost and margin
    for roles that may not see them (SRS 16.4).
    """
    performance = await period_report(
        db,
        period=period,
        timezone_name=(await get_system_settings(db)).timezone,
        stamp=AuditLog.created_at,
        measures={"actions": func.count(AuditLog.id)},
    )
    users_active = (await db.execute(select(func.count(User.id)).where(User.is_active == True))).scalar() or 0  # noqa: E712
    recent = (await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(10))).scalars().all()
    kpis = [
        {"key": "active_users", "label": "Active Users", "value": int(users_active), "format": "number"},
        # __DASHBOARD_KPIS__
    ]
    return ok(
        {
            "kpis": kpis,
            "performance": performance,
            "recent_activity": [
                {"action": a.action, "entity_type": a.entity_type, "entity_id": a.entity_id, "created_at": a.created_at.isoformat()}
                for a in recent
            ],
        }
    )

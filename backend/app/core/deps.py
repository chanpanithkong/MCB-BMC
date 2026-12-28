"""Who is asking, for which authority, with which rights. All of it is read from the database on every request, never
from the token, the browser language or an office header (SRS 15.19, FR-122)."""
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Callable, Dict, Optional
from zoneinfo import ZoneInfo

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import tenancy
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppException, forbidden, unauthorized
from app.core.rbac import LETTERS, role_allows
from app.core.security import decode_token
from app.models.auth import Grant, Role, SystemSetting, Tenant, User, UserSession
from app.models.base import as_utc, utc_now

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class Place:
    """Where one grant counts: everywhere, in one district, or in a territory with everything below it."""

    role: str
    wide: bool
    district_code: Optional[str] = None
    territories: frozenset = frozenset()


@dataclass
class CurrentUser:
    user: User
    tenant: Tenant
    zone: ZoneInfo
    session: Optional[UserSession] = None
    roles: Dict[str, Dict[str, str]] = field(default_factory=dict)       # role code -> module -> letters
    titles: Dict[str, tuple[str, Optional[str]]] = field(default_factory=dict)
    places: list[Place] = field(default_factory=list)

    @property
    def id(self) -> uuid.UUID:
        return self.user.id

    @property
    def username(self) -> str:
        return self.user.username

    @property
    def role_code(self) -> str:
        return ",".join(sorted(self.roles)) or ("INSTALLATION_ADMIN" if self.user.is_installation_admin else "")

    def today(self) -> date:
        return utc_now().astimezone(self.zone).date()

    def has_permission(self, module: str, action: str, resource: Optional[str] = None) -> bool:
        letter = LETTERS.get(action, action)
        return any(role_allows(code, letters, module, letter, resource) for code, letters in self.roles.items())

    def region(self, module: str, action: str, resource: Optional[str] = None):
        """SEC-29: None for the whole authority, else a query of the villages in which this person may do this.
        Someone without a right to the module comes here through a form of another module; then all grants count."""
        letter = LETTERS.get(action, action)
        grants = [g for g in self.places if role_allows(g.role, self.roles.get(g.role, {}), module, letter, resource)] or self.places
        if any(g.wide for g in grants):
            return None
        from app.models.geography import Commune, District, Village

        codes, nodes = {g.district_code for g in grants if g.district_code}, {n for g in grants for n in g.territories}
        return (select(Village.id).join(Commune, Commune.id == Village.commune_id).join(District, District.id == Commune.district_id)
                .where(or_(District.district_code.in_(codes), Village.territory_id.in_(nodes))))

    def only_auditor(self) -> bool:
        return set(self.roles) == {"AUDITOR"}


async def _with_everything_below(db: AsyncSession, top: uuid.UUID) -> set[uuid.UUID]:
    from app.models.jurisdiction import Territory

    found, level = {top}, {top}
    while level:
        level = set((await db.execute(select(Territory.id).where(Territory.parent_id.in_(level)))).scalars()) - found
        found |= level
    return found


async def load_rights(db: AsyncSession, user: User) -> CurrentUser:
    """Grants that are approved, belong to a running day of the authority and to an active role."""
    tenant = await db.get(Tenant, user.tenant_id)
    zone = ZoneInfo(await db.scalar(select(SystemSetting.timezone).where(SystemSetting.tenant_id == user.tenant_id)) or "Asia/Phnom_Penh")
    me = CurrentUser(user=user, tenant=tenant, zone=zone)
    rows = await db.execute(
        select(Role, Grant).options(selectinload(Role.permissions)).join(Grant, Grant.role_id == Role.id)
        .where(Grant.user_id == user.id, Grant.state == "ACTIVE", Grant.expires_on >= me.today()))
    for role, grant in rows.unique().all():
        me.roles[role.code] = {p.module: p.letters for p in role.permissions if p.letters}
        me.titles[role.code] = (role.title, role.title_km)
        below = frozenset(await _with_everything_below(db, grant.territory_id)) if grant.territory_id and not grant.authority_wide else frozenset()
        me.places.append(Place(role.code, grant.authority_wide, grant.district_code, below))
    return me


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    if credentials is None or not credentials.credentials:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Missing Bearer access token")
    try:
        claims = decode_token(credentials.credentials)
        user_id, tenant_id, session_id = uuid.UUID(claims["sub"]), uuid.UUID(claims["tid"]), uuid.UUID(claims["sid"])
        assert claims.get("type") == "access"
    except Exception:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Invalid or expired access token")

    await tenancy.bind(db, "tenant", tenant_id, user_id)
    # Signing out, a suspension or a new password ends the session at once, not only when the token runs out
    now = utc_now()
    session = (await db.execute(select(UserSession).where(UserSession.id == session_id, UserSession.user_id == user_id))).scalar_one_or_none()
    if session is None or session_over(session, now):
        raise unauthorized("ERR_TOKEN_EXPIRED", "This session has ended")
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise unauthorized("ERR_TOKEN_EXPIRED", "User account inactive or missing")
    if now - as_utc(session.last_seen_at) > timedelta(minutes=1):
        session.last_seen_at = now
        await db.commit()
    me = await load_rights(db, user)
    if me.tenant is None or me.tenant.state != "REGISTERED":
        raise unauthorized("ERR_TOKEN_EXPIRED", "This authority is not open")
    me.session = session
    return me


def session_over(session: UserSession, now: datetime) -> bool:
    idle = timedelta(minutes=get_settings().SESSION_IDLE_MINUTES)
    return session.state != "ACTIVE" or as_utc(session.valid_until) <= now or now - as_utc(session.last_seen_at) > idle


def check_assurance(me: CurrentUser) -> None:
    """FR-152: approvals and exports need the second factor in this very session."""
    needed = get_settings().REQUIRE_MFA or (me.session is not None and me.session.identity_provider_id is not None)
    if needed and (me.session is None or me.session.assurance < 2):
        raise AppException(403, "STEP_UP_REQUIRED", "Confirm this step with your authenticator code first.",
                           "សូមបញ្ជាក់ជំហាននេះដោយលេខកូដផ្ទៀងផ្ទាត់ជាមុនសិន។")


def require_permission(module: str, action: str, resource: Optional[str] = None, assurance: bool = False) -> Callable[..., Any]:
    async def _checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not current_user.has_permission(module, action, resource):
            raise forbidden()
        if assurance or LETTERS.get(action, action) == "A":
            check_assurance(current_user)
        return current_user

    return _checker


def get_client_ip(request: Request) -> str:
    # Only nginx sets this header, always to the address it sees
    return (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip() or (request.client.host if request.client else "127.0.0.1")

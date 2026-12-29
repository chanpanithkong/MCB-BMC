"""Start data. Safe on every start-up: everything is looked up before it is added.

A new installation gets one authority and the account `admin` without a password (python -m app.set_password admin).
Demo people and sample records come only with ALLOW_DEMO_LOGINS=true."""
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import tenancy
from app.core.config import get_settings
from app.core.rbac import DEFAULT_RBAC_MATRIX, ROLE_DEFINITIONS
from app.core.security import hash_password
from app.models.auth import Grant, Role, RolePermission, SystemSetting, Tenant, User
from app.models.base import utc_now
from app.models.licensing import Template
from app.services.layouts import FORMS
from app.services.seed_users import SEED_USERS

HOME_CODE, HOME_NAME = "ICT-BMC", "ICT BMC"


async def open_authority(db: AsyncSession, tenant: Tenant) -> dict[str, Role]:
    """Roles with their rights, settings and the standard templates. New modules of a later version are added, changes stay."""
    roles = {r.code: r for r in (await db.execute(select(Role).where(Role.tenant_id == tenant.id))).scalars()}
    for code, (title, title_km, text) in ROLE_DEFINITIONS.items():
        if code not in roles:
            roles[code] = Role(tenant_id=tenant.id, code=code, title=title, title_km=title_km, description=text, is_system=True, state="ACTIVE")
            db.add(roles[code])
    await db.flush()
    for code, rights in DEFAULT_RBAC_MATRIX.items():
        present = set((await db.execute(select(RolePermission.module).where(RolePermission.role_id == roles[code].id))).scalars())
        db.add_all(RolePermission(tenant_id=tenant.id, role_id=roles[code].id, module=m, letters=v) for m, v in rights.items() if m not in present)
    if not await db.scalar(select(func.count(SystemSetting.id)).where(SystemSetting.tenant_id == tenant.id)):
        db.add(SystemSetting(tenant_id=tenant.id, org_name_en=tenant.office_name[:150], org_name_km=tenant.office_name[:150]))
    forms = set((await db.execute(select(Template.form_kind).where(Template.tenant_id == tenant.id))).scalars())
    if set(FORMS) - forms:
        db.add_all(Template(tenant_id=tenant.id, form_kind=k, variant="A", locale=lang, revision_no=1, paper_format="A4", state="DRAFT") for k in FORMS if k not in forms for lang in ("km", "en"))
    # __SEED_MASTER_DATA__  (master data every authority starts with)
    await db.flush()
    return roles


async def seed_initial_data(db: AsyncSession) -> None:
    demo = get_settings().ALLOW_DEMO_LOGINS
    await tenancy.bind(db, "installation")
    tenants = list((await db.execute(select(Tenant).order_by(Tenant.created_at))).scalars())
    if not tenants:
        tenants = [Tenant(office_code=HOME_CODE, office_name=HOME_NAME, state="REGISTERED")]
        db.add(tenants[0])
        await db.flush()
    home = tenants[0]
    roles: dict[str, Role] = {}
    for tenant in tenants:
        if tenant.state == "REGISTERED":
            found = await open_authority(db, tenant)
            roles = found if tenant is home else roles

    names = set((await db.execute(select(User.username))).scalars())
    today = date.today()
    for login, password, role, name_en, name_km, division, position in SEED_USERS:
        installation = role is None
        if login in names or not (demo or installation):
            continue
        user = User(tenant_id=home.id, username=login, password_hash=hash_password(password) if demo else "", full_name_en=name_en, full_name_km=name_km, division=division, position=position, state="ACTIVE", is_active=True,
                    is_installation_admin=installation, enrolled_at=utc_now() if demo else None)
        db.add(user)
        await db.flush()
        db.add(Grant(tenant_id=home.id, user_id=user.id, role_id=roles[role or "ADMINISTRATOR"].id, authority_wide=True, state="ACTIVE", division_at_grant=division, expires_on=today + timedelta(days=365 * 5)))
    # __SEED_USERS__  (demo people are in seed_users.py)
    await db.commit()
    if demo:
        from app.services.demo_data import seed_demo_data

        await seed_demo_data(home.id)

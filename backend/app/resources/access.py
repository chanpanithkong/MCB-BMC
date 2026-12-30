"""M01 Staff access: authorities, staff, roles, grants, sessions."""
from datetime import timedelta

from sqlalchemy import func, select

from app.core import tenancy
from app.core.exceptions import conflict, forbidden, unprocessable
from app.core.rbac import NEVER_TOGETHER, SRS_MODULES, clean_letters
from app.core.security import new_opaque_token
from app.models.auth import Grant, Role, RolePermission, Tenant, User, UserSession
from app.models.geography import District
from app.models.jurisdiction import Territory
from app.services.accounts import check_role_mix, end_sessions, mark_enrolled, next_year, set_password, suspend
from app.services.common import emit_event
from app.services.engine import Action, Ctx, F, Resource, register


# ─── Authorities ───────────────────────────────────────────────────────────
def temporary_password() -> str:
    return f"Tmp-{new_opaque_token()[:14]}-7a"


async def _tenant_create(ctx: Ctx, data: dict) -> None:
    if not ctx.me.user.is_installation_admin:
        raise forbidden("Only an installation administrator registers an authority")
    data["office_code"] = data["office_code"].strip()
    if await ctx.db.scalar(select(func.count(Tenant.id)).where(func.upper(Tenant.office_code) == data["office_code"].upper())):
        raise conflict("DUPLICATE_OFFICE_CODE", "This office code is already reserved in this installation.", "លេខកូដការិយាល័យនេះត្រូវបានកក់រួចហើយ។")


async def _tenant_update(ctx: Ctx, row: Tenant, data: dict) -> None:
    if row.id != ctx.tenant.id and not ctx.me.user.is_installation_admin:
        raise forbidden()
    if "office_code" in data and data["office_code"] != row.office_code:
        raise conflict("INVALID_STATE", "A reserved office code never changes.", "លេខកូដការិយាល័យដែលបានកក់មិនអាចផ្លាស់ប្តូរបានទេ។")


async def _register(ctx: Ctx, row: Tenant, p: dict) -> dict:
    """FR-001: reserves the code and opens the authority with one administrator, who still has to enrol."""
    from app.services.seed import open_authority

    if not ctx.me.user.is_installation_admin:
        raise forbidden("Only an installation administrator registers an authority")
    login = p["administrator_login"].strip().lower()
    db = ctx.db
    await tenancy.bind(db, "installation", row.id, ctx.me.id)
    if await db.scalar(select(func.count(User.id)).where(User.username == login)):
        raise conflict("DUPLICATE_LOGIN", "This login name is already used.", "ឈ្មោះចូលប្រើនេះមានគេប្រើរួចហើយ។")
    row.state = "REGISTERED"
    roles = await open_authority(db, row)
    password = temporary_password()
    user = User(tenant_id=row.id, username=login, full_name_en=p["administrator_name"], division="Administration", position="Administrator", state="ACTIVE", is_active=True, preferred_lang="km")
    set_password(user, password, temporary=True)
    db.add(user)
    await db.flush()
    db.add(Grant(tenant_id=row.id, user_id=user.id, role_id=roles["ADMINISTRATOR"].id, authority_wide=True, state="ACTIVE", division_at_grant=user.division, expires_on=next_year(ctx.today())))
    await db.flush()
    await tenancy.bind(db, "tenant", ctx.tenant.id, ctx.me.id)
    return {"administrator_login": login, "private": {"temporary_password": password}}


async def _tenant_scope(ctx: Ctx, row: Tenant) -> dict:
    return {"read_only": row.read_only}


register(Resource(
    path="tenants", module="iam", model=Tenant, title="Tenants", ui="UI-IAM-01", api=1, purpose="Reserve an authority code across deployments within the same installation.",
    label=lambda r: f"{r.office_code} · {r.office_name}", search=["office_code", "office_name"], editable=None, states=["DRAFT", "REGISTERED"], duplicate="DUPLICATE_OFFICE_CODE",
    fields=[F("office_code", "Office code", pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{1,29}$", max=30, edit=False, help="Letters, digits and hyphens. It stays reserved for good."), F("office_name", "Office name")],
    scope=lambda me: None if me.user.is_installation_admin else Tenant.id == me.tenant.id,
    before_create=_tenant_create, before_update=_tenant_update, extra=_tenant_scope,
    actions=[Action("register", "Register", _register, states=["DRAFT"], api="API-IAM-005", keep_answer=False,
                    help="Opens the authority with its first administrator. The temporary password is shown once.",
                    params=[F("administrator_login", "Login name of the first administrator", pattern=r"^[A-Za-z0-9._-]{3,60}$", max=60), F("administrator_name", "Name of the first administrator", max=120)])]))


# ─── Staff ─────────────────────────────────────────────────────────────────
async def _user_create(ctx: Ctx, data: dict) -> None:
    data["username"] = data["username"].strip().lower()
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as every:      # login names are unique in the whole installation
        if await every.scalar(select(func.count(User.id)).where(User.username == data["username"])):
            raise conflict("DUPLICATE_LOGIN", "This login name is already used.", "ឈ្មោះចូលប្រើនេះមានគេប្រើរួចហើយ។")


def _not_installation_admin(ctx: Ctx, row: User) -> None:
    if row.is_installation_admin and row.id != ctx.me.id:
        raise forbidden("Only the installation administrator changes this account")


async def _user_update(ctx: Ctx, row: User, data: dict) -> None:
    _not_installation_admin(ctx, row)


async def _enrol(ctx: Ctx, row: User, p: dict) -> dict:
    """Starts the enrolment again: new temporary password, no factor, no session."""
    _not_installation_admin(ctx, row)
    if row.id == ctx.me.id:
        raise conflict("INVALID_STATE", "Use My account for your own password.", "សូមប្រើ គណនីរបស់ខ្ញុំ សម្រាប់ពាក្យសម្ងាត់ផ្ទាល់ខ្លួន។")
    password = temporary_password()
    set_password(row, password, temporary=True)
    row.mfa_enabled, row.mfa_secret, row.enrolled_at, row.failed_logins, row.locked_until = False, None, None, 0, None
    row.is_active, row.state = False, "PENDING"
    await end_sessions(ctx.db, row.id)
    return {"private": {"temporary_password": password}}


async def _activate(ctx: Ctx, row: User, p: dict) -> dict:
    """BR-IAM-02: a profile, imported or new, opens only after its owner has verified the enrolment."""
    _not_installation_admin(ctx, row)
    mark_enrolled(row)
    if row.enrolled_at is None:
        raise conflict("ENROLMENT_REQUIRED", "This person has not finished the enrolment: own password and authenticator.",
                       "បុគ្គលនេះមិនទាន់បញ្ចប់ការចុះឈ្មោះទេ៖ ពាក្យសម្ងាត់ផ្ទាល់ខ្លួន និងកម្មវិធីផ្ទៀងផ្ទាត់។")
    row.state, row.is_active = "ACTIVE", True
    return {"activated": True}


async def _suspend(ctx: Ctx, row: User, p: dict) -> dict:
    _not_installation_admin(ctx, row)
    if row.id == ctx.me.id:
        raise conflict("INVALID_STATE", "You cannot suspend yourself.", "អ្នកមិនអាចផ្អាកគណនីខ្លួនឯងបានទេ។")
    return {"sessions_ended": await suspend(ctx.db, row), "reason": p["reason"]}


async def _user_extra(ctx: Ctx, row: User) -> dict:
    grants = (await ctx.db.execute(select(Grant, Role).join(Role, Role.id == Grant.role_id).where(Grant.user_id == row.id).order_by(Grant.expires_on.desc()))).all()
    return {"enrolled": row.enrolled_at is not None, "second_factor": row.mfa_enabled,
            "grants": [{"role": r.title, "district_code": g.district_code, "authority_wide": g.authority_wide, "state": g.state, "expires_on": str(g.expires_on)} for g, r in grants]}


register(Resource(
    path="users", module="iam", model=User, title="Users", ui="UI-IAM-02", api=6, purpose="Require verified enrolment before enabling a migrated account.",
    label=lambda r: f"{r.username} · {r.full_name_en}" if r.full_name_en else r.username, search=["username", "full_name_en", "full_name_km", "division", "position"], editable=None,
    states=["PENDING", "ENROLLED", "ACTIVE", "SUSPENDED"], initial_state="PENDING", duplicate="DUPLICATE_LOGIN",
    fields=[F("username", "Login name", pattern=r"^[A-Za-z0-9._-]{3,60}$", max=60, edit=False), F("full_name_en", "Full name (English)", max=120), F("full_name_km", "Full name (Khmer)", max=120, required=False, listed=False),
            F("division", "Division", max=120), F("position", "Position", max=120), F("phone", "Phone", required=False, pattern=r"^(\+855|0)[1-9][0-9]{7,8}$", max=30, help="For example 012345678"),
            F("email", "E-mail", "email", required=False, max=150, listed=False)],
    before_create=_user_create, before_update=_user_update, extra=_user_extra,
    actions=[Action("activate", "Activate", _activate, states=["PENDING", "ENROLLED", "SUSPENDED"], api="API-IAM-010", help="Opens the account after its owner has enrolled."),
             Action("enrol", "Start enrolment", _enrol, keep_answer=False, help="Gives a temporary password, shown once. The person then chooses an own password and connects an authenticator."),
             Action("suspend", "Suspend", _suspend, states=["ACTIVE", "ENROLLED", "PENDING"], params=[F("reason", "Reason", "long")], help="Ends every session of this person at once.")]))


# ─── Roles ─────────────────────────────────────────────────────────────────
async def _role_check(ctx: Ctx, data: dict, row: Role | None = None) -> None:
    if row is not None and row.is_system and "code" in data:
        raise conflict("INVALID_STATE", "The code of a standard role never changes.", "លេខកូដតួនាទីស្តង់ដារមិនអាចផ្លាស់ប្តូរបានទេ។")
    rights = data.get("rights")
    if rights is None:
        return
    unknown = set(rights) - set(SRS_MODULES) - {"dashboard", "notifications", "settings"}
    if unknown:
        raise unprocessable("ERR_VALIDATION_FAILED", f"Unknown module: {', '.join(sorted(unknown))}", details=[{"field": "rights"}])
    if {"C", "U", "M"} & set(rights.get("app", "")) and "A" in rights.get("rev", ""):
        raise conflict("ROLE_CONFLICT", "One role cannot take in and authorize cases.", "តួនាទីមួយមិនអាចទទួលពាក្យ និងអនុម័តករណីបានទេ។")


async def _role_update(ctx: Ctx, row: Role, data: dict) -> None:
    await _role_check(ctx, data, row)
    rights = data.get("rights")
    if rights is not None:
        if row.code == "ADMINISTRATOR" and "M" not in rights.get("iam", ""):
            raise conflict("INVALID_STATE", "Administrators must keep the right to manage staff access.", "អ្នកគ្រប់គ្រងត្រូវរក្សាសិទ្ធិគ្រប់គ្រងការចូលប្រើ។")
        await _write_rights(ctx, row, rights)


async def _write_rights(ctx: Ctx, row: Role, rights: dict) -> None:
    present = {p.module: p for p in (await ctx.db.execute(select(RolePermission).where(RolePermission.role_id == row.id))).scalars()}
    for module in {*present, *rights, "dashboard", "notifications"}:
        letters = clean_letters(rights.get(module, "V" if module in ("dashboard", "notifications") else ""))
        if module in present:
            present[module].letters = letters
        elif letters:
            ctx.db.add(RolePermission(role_id=row.id, module=module, letters=letters))


async def _role_created(ctx: Ctx, row: Role) -> None:
    await _write_rights(ctx, row, {})


async def _role_extra(ctx: Ctx, row: Role) -> dict:
    rows = (await ctx.db.execute(select(RolePermission).where(RolePermission.role_id == row.id))).scalars()
    return {"rights": {p.module: p.letters for p in rows if p.letters}, "is_system": row.is_system, "never_with": sorted({c for pair in NEVER_TOGETHER if row.code in pair for c in pair} - {row.code})}


GRANT_PLACE = [F("district_code", "District code", max=30, required=False, help="District of the premises this person may work on."), F("territory_id", "Territory", ref="territories", required=False),
               F("authority_wide", "Whole authority", "bool", required=False, help="Needs the approval of a second administrator.")]


async def _nobody_else_approves(ctx: Ctx, role: Role) -> bool:
    """A new authority has one administrator, so nobody could approve the second one. Only for a role that approves grants itself; every other role waits."""
    letters = await ctx.db.scalar(select(RolePermission.letters).where(RolePermission.role_id == role.id, RolePermission.module == "iam"))
    if "A" not in (letters or ""):
        return False
    others = await ctx.db.scalar(select(func.count(Grant.id)).join(User, User.id == Grant.user_id).join(RolePermission, RolePermission.role_id == Grant.role_id).where(
        Grant.tenant_id == ctx.tenant.id, Grant.user_id != ctx.me.id, Grant.state == "ACTIVE", Grant.expires_on >= ctx.today(), User.is_active.is_(True), RolePermission.module == "iam", RolePermission.letters.contains("A")))
    return not others


async def _grant_check(ctx: Ctx, data: dict) -> None:
    """A grant covers a place, or the whole authority after a second person agreed (SRS 10.3.1)."""
    user, role = await ctx.get(User, data["user_id"], "user_id"), await ctx.get(Role, data["role_id"], "role_id")
    if data["expires_on"] < ctx.today():
        raise unprocessable("ERR_VALIDATION_FAILED", "The last day of a grant cannot be in the past", "ថ្ងៃចុងក្រោយមិនអាចនៅអតីតកាលទេ", [{"field": "expires_on"}])
    if not (data.get("district_code") or data.get("territory_id") or data.get("authority_wide")):
        raise unprocessable("GRANT_WITHOUT_PLACE", "Choose a district, a territory or the whole authority", "សូមជ្រើសរើសស្រុក ដែនដី ឬអាជ្ញាធរទាំងមូល", [{"field": "district_code"}])
    if data.get("district_code") and not await ctx.db.scalar(select(func.count(District.id)).where(District.district_code == data["district_code"])):
        raise unprocessable("UNKNOWN_REFERENCE", "This district code is not in the register", "លេខកូដស្រុកនេះមិនមានក្នុងបញ្ជីទេ", [{"field": "district_code"}])
    if data.get("territory_id"):
        await ctx.get(Territory, data["territory_id"], "territory_id")
    await check_role_mix(ctx.db, user.id, role, ctx.today())
    if user.id == ctx.me.id:
        raise forbidden("Nobody gives a role to themselves")
    data["division_at_grant"] = user.division
    alone = bool(data.get("authority_wide")) and await _nobody_else_approves(ctx, role)
    data["state"] = "WAITING" if data.get("authority_wide") and not alone else "ACTIVE"
    if alone:
        await emit_event(ctx.db, "grants.without_second_person", f"users:{user.id}", ctx.me.username, {"role": role.code, "reason": "No other administrator can approve"})


async def _assign(ctx: Ctx, row: Role, p: dict) -> dict:
    data = {**p, "role_id": row.id, "expires_on": p.get("expires_on") or next_year(ctx.today())}
    await _grant_check(ctx, data)
    grant = Grant(**data)
    ctx.db.add(grant)
    await ctx.db.flush()
    return {"grant_id": str(grant.id), "grant_state": grant.state}


register(Resource(
    path="roles", module="iam", model=Role, title="Roles", ui="UI-IAM-03", api=11, purpose="Prevent combining intake and final authorization on one account.",
    label=lambda r: r.title, search=["code", "title", "title_km"], editable=None, states=["DRAFT", "ACTIVE"], initial_state="ACTIVE", duplicate="DUPLICATE_ROLE", order="title",
    fields=[F("code", "Role code", pattern=r"^[A-Z][A-Z0-9_]{1,39}$", max=40, edit=False, help="Capital letters, digits and _"), F("title", "Title", max=120), F("title_km", "Title (Khmer)", max=120, required=False),
            F("description", "Description", "long", required=False, listed=False), F("rights", "Rights", "map", required=False, listed=False, help="Module and letters: V view, C create, U edit, M controlled operation, A authorize")],
    before_create=_role_check, before_update=_role_update, after_create=_role_created, extra=_role_extra,
    actions=[Action("assign", "Assign", _assign, states=["ACTIVE"], api="API-IAM-015", help="Gives this role to a member of staff by a new grant.",
                    params=[F("user_id", "User", ref="users"), *GRANT_PLACE, F("expires_on", "Last day", "day", required=False, help="One year from today when empty.")])]))


# ─── Grants ────────────────────────────────────────────────────────────────
async def _approve_grant(ctx: Ctx, row: Grant, p: dict) -> dict:
    if row.created_by == ctx.me.id or row.user_id == ctx.me.id:
        raise forbidden("A second administrator approves this grant")
    row.state = "ACTIVE"
    return {}


async def _expire(ctx: Ctx, row: Grant, p: dict) -> dict:
    """FR-007: the last valid day becomes yesterday in the time zone of the authority."""
    if row.user_id == ctx.me.id:
        raise forbidden("Nobody ends their own grant")
    row.state = "EXPIRED"
    row.expires_on = min(row.expires_on, ctx.today() - timedelta(days=1))
    return {"last_day": str(row.expires_on)}


async def _grant_update(ctx: Ctx, row: Grant, data: dict) -> None:
    merged = {k: getattr(row, k) for k in ("user_id", "role_id", "district_code", "territory_id", "authority_wide", "expires_on")} | data
    if merged["expires_on"] < ctx.today():
        raise unprocessable("ERR_VALIDATION_FAILED", "The last day of a grant cannot be in the past", "ថ្ងៃចុងក្រោយមិនអាចនៅអតីតកាលទេ", [{"field": "expires_on"}])
    if row.user_id == ctx.me.id:
        raise forbidden("Nobody changes their own grant")


register(Resource(
    path="grants", module="iam", model=Grant, title="Grants", ui="UI-IAM-04", api=16, purpose="Withdraw a district grant at the configured local boundary.",
    label=lambda r: f"{r.district_code or ('*' if r.authority_wide else '')} → {r.expires_on}", search=["district_code"], editable=["ACTIVE", "WAITING"], states=["WAITING", "ACTIVE", "EXPIRED"],
    fields=[F("user_id", "User", ref="users", edit=False), F("role_id", "Role", ref="roles", edit=False), *[F(f.name, f.label, f.kind, required=False, ref=f.ref, max=f.max, help=f.help, edit=False) for f in GRANT_PLACE],
            F("expires_on", "Last day", "day", help="The grant works until the end of this day in the time zone of the authority.")],
    before_create=_grant_check, before_update=_grant_update,
    actions=[Action("expire", "Expire", _expire, states=["ACTIVE", "WAITING"], api="API-IAM-020", help="Withdraws the grant now."),
             Action("approve", "Approve", _approve_grant, letter="A", states=["WAITING"], help="A second administrator confirms a grant for the whole authority.")]))


# ─── Sessions ──────────────────────────────────────────────────────────────
async def _revoke(ctx: Ctx, row: UserSession, p: dict) -> dict:
    row.state = "REVOKED"
    others = await end_sessions(ctx.db, row.user_id) if p.get("all_sessions") else 0
    return {"other_sessions_ended": others}


register(Resource(
    path="sessions", module="iam", model=UserSession, title="Sessions", ui="UI-IAM-05", api=21, purpose="Invalidate refresh access on staff suspension.",
    label=lambda r: r.device_ref[:40], search=["device_ref", "ip_address"], creatable=False, patch=False, states=["ACTIVE", "REVOKED"], initial_state="ACTIVE",
    fields=[F("user_id", "User", ref="users"), F("valid_until", "Valid until", "time"), F("device_ref", "Device"), F("ip_address", "IP address", required=False), F("last_seen_at", "Last seen", "time", required=False)],
    actions=[Action("revoke", "Revoke", _revoke, states=["ACTIVE"], api="API-IAM-025", params=[F("all_sessions", "End all sessions of this person", "bool", required=False)])]))


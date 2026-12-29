"""What every module relies on: rights, isolation, versions, idempotency, the event chain."""
import uuid

import pytest
from sqlalchemy.exc import ProgrammingError
from sqlalchemy import select, text

from app.core import tenancy
from app.core.rbac import DEFAULT_RBAC_MATRIX
from app.models.auth import Tenant
from app.models.geography import Province
from app.models.oversight import Event
from app.resources.oversight import check_chain
from app.services.engine import RESOURCES
from tests.conftest import API, home_id, unique

pytestmark = pytest.mark.asyncio


async def second_authority(people):
    """Authority B with its own first administrator, signed in."""
    admin = await people("admin")
    row = await admin.create("tenants", office_code=unique("B-"), office_name="Authority B")
    login = unique("b").lower()
    done = await admin.act("tenants", row, "register", administrator_login=login, administrator_name="First administrator")
    temporary = done["outcome"]["private"]["temporary_password"]
    step = (await admin.client.post(f"{API}/auth/login", json={"username": login, "password": temporary})).json()["data"]
    await admin.client.post(f"{API}/auth/login/new-password", json={"change_token": step["change_token"], "new_password": "Chosen@2027x"})
    return row, await people(login, "Chosen@2027x")


async def test_health(client):
    assert (await client.get("/health/live")).status_code == 200
    assert (await client.get("/health/ready")).status_code == 200


async def test_every_list_needs_a_right_and_opens_for_its_role(client, people):
    keepers = {"iam": "administrator", "geo": "registrar", "cus": "intake", "sit": "intake", "app": "intake", "mig": "migration", "aud": "auditor", "jur": "policy", "loc": "language", "gov": "privacy", "ops": "operations", "rev": "reviewer", "lic": "approver", "ren": "intake", "doc": "registrar", "rpt": "analyst"}
    assert len(RESOURCES) == 80
    for path, res in RESOURCES.items():
        assert (await client.get(f"{API}/{path}")).status_code == 401
        rows = await (await people(keepers[res.module])).get(f"/{path}?page_size=5")
        assert rows, f"no sample record in {path}"
        one = await (await people(keepers[res.module])).get(f"/{path}/{rows[0]['id']}")
        assert one["id"] == rows[0]["id"]


async def test_rights_follow_the_matrix(people):
    """SRS 16: M does not include the other letters, and a role without V sees nothing."""
    demo = {"ADMINISTRATOR": "administrator", "REGISTRAR": "registrar", "INTAKE_CLERK": "intake", "REVIEWER": "reviewer", "APPROVER": "approver", "ANALYST": "analyst", "MIGRATION_LEAD": "migration", "AUDITOR": "auditor",
            "POLICY_MANAGER": "policy", "LOCALIZATION_LEAD": "language", "PRIVACY_OFFICER": "privacy", "OPERATIONS_LEAD": "operations"}
    for role, login in demo.items():
        who = await people(login)
        me = await who.get("/auth/me")
        assert me["permissions"] == DEFAULT_RBAC_MATRIX[role]
        for path, res in RESOURCES.items():
            letters = DEFAULT_RBAC_MATRIX[role].get(res.module, "")
            await who.get(f"/{path}?page_size=1", 200 if "V" in letters else 403)
            may_create = "C" in me["resource_permissions"][path]
            r = await who.client.post(f"{API}/{path}", headers={"Authorization": f"Bearer {who.token}"}, json={"no_such_field": 1})
            assert r.status_code == (422 if may_create else 403), (role, path, r.text)


async def test_an_exact_reference_returns_one_record_and_a_foreign_one_nothing(people):
    """AC-002 ... AC-120 (even numbers): the same rule for every list."""
    registrar = await people("registrar")
    rows = await registrar.get("/provinces")
    assert len(rows) >= 2
    found = await registrar.get(f"/provinces?q={rows[0]['id']}")
    assert [r["id"] for r in found] == [rows[0]["id"]]
    _, other = await second_authority(people)
    me = await other.get("/auth/me")
    assert set(me["permissions"]) == set(DEFAULT_RBAC_MATRIX["ADMINISTRATOR"])
    # An administrator of B with every right still sees nothing of A
    role = next(r for r in await other.get("/roles?page_size=100") if r["code"] == "ADMINISTRATOR")
    everything = {m: "VCUM" for m in ("iam", "geo", "sit", "app", "mig", "aud", "jur", "loc", "gov", "ops", "cus", "lic", "rev", "ren", "doc", "rpt")}
    await other.patch("roles", role, rights=everything)
    administrator, keepers = await people("administrator"), {"geo": "registrar", "cus": "intake", "sit": "intake", "app": "intake", "mig": "migration", "aud": "auditor", "jur": "policy", "loc": "language", "gov": "privacy", "ops": "operations", "rev": "reviewer", "lic": "approver", "ren": "intake", "doc": "registrar", "rpt": "analyst"}
    for path, res in RESOURCES.items():
        mine = await (await people(keepers[res.module]) if res.module in keepers else administrator).get(f"/{path}?page_size=5")
        theirs = {r["id"] for r in await other.get(f"/{path}?page_size=100")}
        for row in mine:
            assert row["id"] not in theirs, path
            error = await other.get(f"/{path}/{row['id']}", 404)
            assert row["label"] not in str(error)
            assert await other.get(f"/{path}?q={row['id']}") == []


async def test_a_session_of_one_authority_cannot_write_for_another(people):
    other, _ = await second_authority(people)
    async with tenancy.tenant_session(await home_id()) as db:
        db.add(Province(tenant_id=uuid.UUID(other["id"]), branch_code="X", name_kh="x", name_en="x", state="DRAFT"))
        with pytest.raises(PermissionError):
            await db.flush()


async def test_before_sign_in_nothing_is_readable():
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        await tenancy.bind(db, "none")
        assert (await db.execute(select(Province))).scalars().all() == []
        assert (await db.execute(select(Tenant))).scalars().all()      # the list of authorities itself is protected by its endpoint


async def test_a_stale_version_keeps_the_first_change(people):
    registrar = await people("registrar")
    row = await registrar.create("provinces", branch_code=unique("0"), name_kh="ខេត្ត", name_en="Old")
    await registrar.patch("provinces", row, name_en="First")
    error = await registrar.patch("provinces", row, 409, name_en="Second")
    assert error["code"] == "STALE_VERSION" and error["details"]["row_version"] == row["row_version"] + 1
    assert (await registrar.get(f"/provinces/{row['id']}"))["name_en"] == "First"


async def test_the_same_key_works_once(people):
    registrar = await people("registrar")
    body, key = {"branch_code": unique("0"), "name_kh": "ខេត្ត", "name_en": "Once"}, {"Idempotency-Key": str(uuid.uuid4())}
    first = await registrar.post("/provinces", body, 201, headers=key)
    again = await registrar.post("/provinces", body, 201, headers=key)
    assert first["id"] == again["id"]
    error = await registrar.post("/provinces", {**body, "name_en": "Other"}, 409, headers=key)
    assert error["code"] == "IDEMPOTENCY_KEY_REUSED"


async def test_input_is_checked_and_not_repeated(client, people):
    registrar = await people("registrar")
    r = await client.post(f"{API}/provinces", headers={"Authorization": f"Bearer {registrar.token}"}, json={"branch_code": "001x", "name_kh": "  ", "name_en": "secret-value", "tenant_id": str(uuid.uuid4())})
    assert r.status_code == 422 and "secret-value" not in r.text
    assert {d["field"] for d in r.json()["error"]["details"]} >= {"name_kh", "tenant_id"} and r.json()["request_id"] == r.headers["X-Request-ID"]


async def test_the_event_chain_shows_a_change(own_db):
    assert await check_chain(own_db) is None
    event = (await own_db.execute(select(Event).order_by(Event.seq_no).limit(1).offset(1))).scalar_one()
    if own_db.get_bind().dialect.name != "sqlite":       # on PostgreSQL the role of the application cannot change an event at all (SEC-18)
        with pytest.raises(ProgrammingError, match="permission denied"):
            await own_db.execute(text("update events set actor_ref = 'somebody' where id = :i"), {"i": event.id})
        await own_db.rollback()
        return
    await own_db.execute(text("update events set actor_ref = 'somebody' where id = :i"), {"i": event.id.hex})
    own_db.expunge_all()
    assert await check_chain(own_db) == event.seq_no
    await own_db.rollback()


async def test_settings_dashboard_notifications(people):
    admin = await people("administrator")
    s = await admin.call("PATCH", "/settings", json={"address": "Phnom Penh"})
    assert s["address"] == "Phnom Penh"
    assert (await admin.call("PATCH", "/settings", 422, json={"default_lang": "fr"}))["code"] == "ERR_VALIDATION_FAILED"
    for name in ("administrator", "registrar", "intake", "auditor", "analyst"):
        who = await people(name)
        d = await who.get("/dashboard/summary?period=7d")
        assert d["performance"]["series"]
        assert "items" in await who.get("/notifications")
    await (await people("registrar")).get("/audit-logs", 403)
    assert await (await people("auditor")).get("/audit-logs")

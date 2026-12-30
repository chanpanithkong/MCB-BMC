"""M01 Staff access and sign-in. AC numbers are those of the SRS."""
import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy import select, update

from app.core import tenancy
from app.core.config import get_settings
from app.core.security import generate_totp_code
from app.models.auth import Grant, LoginHistory, Notification, RefreshToken, User, UserSession
from app.models.base import utc_now
from tests.conftest import API, PASSWORDS, Person, login_as, unique

pytestmark = pytest.mark.asyncio
OWN = "Own-choice@2027"


async def new_person(people, role: str | None = None, **more):
    """An activated member of staff with an own password. Returns the record and the signed-in person."""
    admin = await people("administrator")
    login = unique("u").lower()
    row = await admin.create("users", username=login, full_name_en="Test Person", division="Licensing", position="Officer", **more)
    temporary = (await admin.act("users", row, "enrol"))["outcome"]["private"]["temporary_password"]
    step = (await admin.client.post(f"{API}/auth/login", json={"username": login, "password": temporary})).json()["data"]
    done = (await admin.client.post(f"{API}/auth/login/new-password", json={"change_token": step["change_token"], "new_password": OWN})).json()["data"]
    assert done == {"waiting_for_activation": True}
    await admin.act("users", row, "activate")
    if role:
        record = next(r for r in await admin.get("/roles?page_size=100") if r["code"] == role)
        await admin.act("roles", record, "assign", user_id=row["id"], district_code="0102")
    return await admin.get(f"/users/{row['id']}"), Person(admin.client, await login_as(admin.client, login, OWN))


async def test_ac001_an_office_code_is_reserved_once(people):
    admin = await people("admin")
    code = unique("BMC")
    row = await admin.create("tenants", office_code=code, office_name="One")
    await admin.act("tenants", row, "register", administrator_login=unique("a").lower(), administrator_name="A")
    error = await admin.create("tenants", 409, office_code=code.lower(), office_name="Two")
    assert error["code"] == "DUPLICATE_OFFICE_CODE"
    # Only the installation administrator registers; an administrator sees the own authority only
    own = await people("administrator")
    await own.create("tenants", 403, office_code=unique("C"), office_name="Three")
    assert len(await own.get("/tenants?page_size=100")) == 1 and len(await admin.get("/tenants?page_size=100")) > 1


async def test_ac003_five_imported_profiles_give_no_login(people, own_db):
    admin = await people("administrator")
    for _ in range(5):
        row = await admin.create("users", username=unique("imp").lower(), full_name_en="Imported", division="Licensing", position="Clerk")
        assert row["state"] == "PENDING"
        assert (await admin.act("users", row, "activate", 409))["code"] == "ENROLMENT_REQUIRED"
        user = (await own_db.execute(select(User).where(User.username == row["username"]))).scalar_one()
        assert not user.is_active and user.password_hash == ""
        r = await admin.client.post(f"{API}/auth/login", json={"username": row["username"], "password": "Anything@2027"})
        assert r.status_code == 401


async def test_ac005_intake_and_approval_never_meet(people):
    admin = await people("administrator")
    row, _ = await new_person(people, "INTAKE_CLERK")
    roles = {r["code"]: r for r in await admin.get("/roles?page_size=100")}
    error = await admin.act("roles", roles["APPROVER"], "assign", 409, user_id=row["id"], district_code="0102")
    assert error["code"] == "ROLE_CONFLICT"
    grant = {"user_id": row["id"], "role_id": roles["APPROVER"]["id"], "district_code": "0102", "expires_on": "2090-01-01"}
    assert (await admin.create("grants", 409, **grant))["code"] == "ROLE_CONFLICT"
    assert (await admin.create("roles", 409, code=unique("R"), title="Both", rights={"app": "VCUM", "rev": "VA"}))["code"] == "ROLE_CONFLICT"
    assert (await admin.create("grants", 422, **{**grant, "role_id": roles["ANALYST"]["id"], "district_code": None}))["code"] == "GRANT_WITHOUT_PLACE"


async def test_ac007_a_grant_ends_at_local_midnight(people, own_db):
    row, person = await new_person(people, "ANALYST")
    await person.get("/provinces")
    today = (await person.get("/auth/me"))["today"]
    await own_db.execute(update(Grant).where(Grant.user_id == uuid.UUID(row["id"])).values(expires_on=date.fromisoformat(today)))
    await own_db.commit()
    await person.get("/provinces")                       # the last day still counts
    await own_db.execute(update(Grant).where(Grant.user_id == uuid.UUID(row["id"])).values(expires_on=date.fromisoformat(today) - timedelta(days=1)))
    await own_db.commit()
    await person.get("/provinces", 403)
    # The action does the same at once
    row, person = await new_person(people, "ANALYST")
    admin = await people("administrator")
    grant = (await admin.get(f"/grants?user_id={row['id']}"))[0]
    await admin.act("grants", grant, "expire")
    await person.get("/provinces", 403)


async def test_a_grant_for_the_whole_authority_needs_two_administrators(people):
    admin, second = await people("administrator"), await people("admin")
    row, person = await new_person(people)
    role = next(r for r in await admin.get("/roles?page_size=100") if r["code"] == "ANALYST")
    grant = await admin.create("grants", user_id=row["id"], role_id=role["id"], authority_wide=True, expires_on="2090-01-01")
    assert grant["state"] == "WAITING"
    await person.get("/provinces", 403)
    await admin.act("grants", grant, "approve", 403)
    await second.act("grants", grant, "approve")
    await person.get("/provinces")
    me = await admin.get("/auth/me")
    await admin.create("grants", 403, user_id=me["id"], role_id=role["id"], district_code="0102", expires_on="2090-01-01")


async def test_the_first_administrator_can_appoint_the_second(people):
    """A new authority has one administrator. Only while nobody else can approve, and only for that role, the grant works at once and is recorded."""
    from app.models.oversight import Event
    from tests.test_foundation import second_authority

    authority, first = await second_authority(people)
    roles = {r["code"]: r for r in await first.get("/roles?page_size=100")}

    async def staff():
        row = await first.create("users", username=unique("s").lower(), full_name_en="Staff", division="Office", position="Staff")
        temporary = (await first.act("users", row, "enrol"))["outcome"]["private"]["temporary_password"]
        step = (await first.client.post(f"{API}/auth/login", json={"username": row["username"], "password": temporary})).json()["data"]
        await first.client.post(f"{API}/auth/login/new-password", json={"change_token": step["change_token"], "new_password": OWN})
        await first.act("users", row, "activate")
        return row

    async def give(row, code):
        return (await first.act("roles", roles[code], "assign", user_id=row["id"], authority_wide=True))["outcome"]

    clerk, helper, third = await staff(), await staff(), await staff()
    waiting = await give(clerk, "ANALYST")
    assert waiting["grant_state"] == "WAITING"                                   # another role still needs a second person
    assert (await give(helper, "ADMINISTRATOR"))["grant_state"] == "ACTIVE"
    async with tenancy.tenant_session(uuid.UUID(authority["id"])) as db:
        noted = (await db.execute(select(Event).where(Event.event_type == "grants.without_second_person", Event.object_ref == f"users:{helper['id']}"))).scalars().all()
    assert len(noted) == 1
    assert (await give(third, "ADMINISTRATOR"))["grant_state"] == "WAITING"      # now there is somebody who can approve
    second = await people(helper["username"], OWN)
    await second.act("grants", {"id": waiting["grant_id"]}, "approve")
    await (await people(clerk["username"], OWN)).get("/provinces")


async def test_ac009_a_suspension_ends_every_session(people):
    row, person = await new_person(people, "ANALYST")
    client = person.client
    await client.post(f"{API}/sessions/login", json={"username": row["username"], "password": OWN})
    admin = await people("administrator")
    done = await admin.act("users", row, "suspend", reason="Left the office")
    assert done["outcome"]["sessions_ended"] == 2
    await person.get("/auth/me", 401)
    assert (await client.post(f"{API}/sessions/refresh", headers={"X-CSRF-Token": client.cookies["mbl_csrf"]})).status_code == 401
    assert (await client.post(f"{API}/auth/login", json={"username": row["username"], "password": OWN})).status_code == 401


async def test_one_session_can_be_revoked(people):
    row, person = await new_person(people)
    admin = await people("administrator")
    session = (await admin.get(f"/sessions?user_id={row['id']}&state=ACTIVE"))[0]
    await admin.act("sessions", session, "revoke")
    await person.get("/auth/me", 401)
    # Only signing in makes a session
    await admin.create("sessions", 403, user_id=row["id"], valid_until="2090-01-01T00:00:00Z", device_ref="x")


async def test_refresh_tokens_rotate_and_a_copy_ends_the_session(client, own_db):
    async def renew(pair: tuple[str, str], **headers):
        client.cookies.clear()
        return await client.post(f"{API}/auth/refresh", headers={"Cookie": f"mbl_refresh={pair[0]}", "X-CSRF-Token": pair[1], **headers})

    def pair():
        return client.cookies["mbl_refresh"], client.cookies["mbl_csrf"]

    answer = await client.post(f"{API}/auth/login", json={"username": "analyst", "password": PASSWORDS["analyst"]})
    set_by = {c.split("=")[0]: c.lower() for c in answer.headers.get_list("set-cookie")}
    assert "refresh_token" not in answer.json()["data"]                                          # SEC-03: no script ever sees it
    assert "httponly" in set_by["mbl_refresh"] and "samesite=strict" in set_by["mbl_refresh"] and "path=/api" in set_by["mbl_refresh"]
    first = pair()
    # SEC-09: without the second value, or from the page of another site, nothing is renewed
    for wrong in ({"X-CSRF-Token": ""}, {"X-CSRF-Token": "guess"}, {"Origin": "https://evil.example"}, {"Origin": "null"}):
        refused = await renew(first, **wrong)
        assert refused.status_code == 403 and refused.json()["error"]["code"] == "CSRF_REFUSED"
    fresh = await renew(first, Origin="http://test")
    second, token = pair(), fresh.json()["data"]["access_token"]
    assert fresh.status_code == 200 and second[0] != first[0]
    await own_db.execute(update(RefreshToken).where(RefreshToken.used_at.is_not(None)).values(used_at=utc_now() - timedelta(minutes=5)))
    await own_db.commit()
    assert (await renew(first)).status_code == 401
    assert (await renew(second)).status_code == 401
    assert (await client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})).status_code == 401


async def test_a_session_ends_when_nobody_uses_it(client, own_db):
    token = await login_as(client, "analyst")
    person = Person(client, token)
    await person.get("/auth/me")
    await own_db.execute(update(UserSession).where(UserSession.state == "ACTIVE").values(last_seen_at=utc_now() - timedelta(minutes=31)))
    await own_db.commit()
    await person.get("/auth/me", 401)


async def test_five_wrong_passwords_lock_the_account(people, own_db):
    row, person = await new_person(people)
    for _ in range(5):
        r = await person.client.post(f"{API}/auth/login", json={"username": row["username"], "password": "Wrong@2027x"})
        assert r.status_code == 401
    r = await person.client.post(f"{API}/auth/login", json={"username": row["username"], "password": OWN})
    assert r.status_code == 429 and r.json()["error"]["code"] == "ERR_LOCKED"
    told = (await own_db.execute(select(Notification).where(Notification.title == "An account was locked", Notification.message.startswith(row["username"] + ":")))).scalars().all()
    assert [n.role_code for n in told] == ["ADMINISTRATOR"]       # SEC-19


async def test_enrolment_with_authenticator(client, monkeypatch, own_db):
    monkeypatch.setattr(get_settings(), "REQUIRE_MFA", True)
    step = (await client.post(f"{API}/auth/login", json={"username": "privacy2", "password": PASSWORDS["privacy2"]})).json()["data"]
    assert step["mfa_setup_required"] and "access_token" not in step and step["qr_svg"].startswith("<svg")
    bad = await client.post(f"{API}/auth/login/enrol", json={"setup_token": step["setup_token"], "code": "000000"})
    assert bad.status_code == 401
    done = (await client.post(f"{API}/auth/login/enrol", json={"setup_token": step["setup_token"], "code": generate_totp_code(step["secret"])})).json()["data"]
    assert done["user"]["assurance"] == 2
    user = (await own_db.execute(select(User).where(User.username == "privacy2"))).scalar_one()
    assert step["secret"] not in (user.mfa_secret or "")           # stored encrypted
    again = (await client.post(f"{API}/auth/login", json={"username": "privacy2", "password": PASSWORDS["privacy2"]})).json()["data"]
    assert again == {"mfa_required": True, "username": "privacy2"}
    ok = (await client.post(f"{API}/auth/login", json={"username": "privacy2", "password": PASSWORDS["privacy2"], "totp_code": generate_totp_code(step["secret"])})).json()["data"]
    person = Person(client, ok["access_token"])
    # A session that lost its second factor cannot approve or export until step-up
    await own_db.execute(update(UserSession).where(UserSession.user_id == user.id).values(assurance=1))
    await own_db.commit()
    assert (await person.get("/reports/RPT-18?format=csv", 403))["code"] == "STEP_UP_REQUIRED"
    assert (await person.post("/auth/step-up", {"code": "000000"}, 403))["code"] == "INVALID_MFA"
    await person.post("/auth/step-up", {"code": generate_totp_code(step["secret"])})
    await person.get("/reports/RPT-18?format=csv")
    assert (await person.post("/auth/mfa/disable", {"password": PASSWORDS["privacy2"]}, 409))["code"] == "INVALID_STATE"
    await own_db.execute(update(User).where(User.username == "privacy2").values(mfa_enabled=False, mfa_secret=None))
    await own_db.commit()


async def test_demo_passwords_work_on_a_test_system_only(client, monkeypatch):
    assert (await client.get(f"{API}/auth/demo-accounts")).json()["data"]
    monkeypatch.setattr(get_settings(), "ALLOW_DEMO_LOGINS", False)
    assert (await client.get(f"{API}/auth/demo-accounts")).json()["data"] == []
    r = await client.post(f"{API}/auth/login", json={"username": "analyst", "password": PASSWORDS["analyst"]})
    assert r.status_code == 403 and r.json()["error"]["code"] == "ERR_DEMO_PASSWORD"


async def test_no_answer_and_no_log_holds_a_secret(people, own_db):
    admin = await people("administrator")
    row, person = await new_person(people)
    text = str(await admin.get(f"/users/{row['id']}")) + str(await person.get("/auth/me")) + str(await (await people("auditor")).get("/audit-logs?page_size=100"))
    for word in ("password_hash", "mfa_secret", "$argon2", "Tmp-"):
        assert word not in text
    assert (await own_db.execute(select(LoginHistory).where(LoginHistory.username_attempted == row["username"]))).scalars().first()


async def test_console_password_opens_the_first_administrator(client, own_db):
    from app.core.database import AsyncSessionLocal
    from app.core.exceptions import AppException
    from app.set_password import change

    row = (await own_db.execute(select(User).where(User.username == "operations2"))).scalar_one()
    before = row.password_hash
    async with AsyncSessionLocal() as db:
        await change(db, "operations2", "Console@2027x")
    await login_as(client, "operations2", "Console@2027x")
    async with AsyncSessionLocal() as db:
        with pytest.raises(AppException):
            await change(db, "nobody", "Console@2027x")
    await own_db.execute(update(User).where(User.username == "operations2").values(password_hash=before))
    await own_db.commit()

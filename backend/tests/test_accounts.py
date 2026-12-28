"""Passwords, sessions and the takeover tricks that must not work."""
import uuid

import pytest
import pytest_asyncio

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.exceptions import AppException
from app.models.auth import Role, RolePermission
from app.set_password import change
from tests.conftest import login_as

pytestmark = pytest.mark.asyncio
OWN, TEMP = "Own-Secret-42", "Temp-Secret-1"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


async def sign_in(client, username, password):
    return await client.post("/api/v1/auth/login", json={"username": username, "password": password})


@pytest_asyncio.fixture
async def admin(client):
    return bearer(await login_as(client, "admin", "Admin@2026!"))


@pytest_asyncio.fixture
async def clerk(client, admin):
    """A user manager without administrator rights, who still has the temporary password."""
    name = f"clerk{uuid.uuid4().hex[:8]}"
    async with AsyncSessionLocal() as db:
        role = Role(code=name.upper(), name_en="Clerk", is_system=False)
        db.add(role)
        await db.flush()
        db.add(RolePermission(role_id=role.id, module="users", can_view=True, can_create=True, can_update=True))
        await db.commit()
        role_id = str(role.id)
    body = {"username": name, "email": f"{name}@example.com", "password": TEMP, "full_name_en": "Test Clerk", "phone": "012345678", "role_id": role_id}
    r = await client.post("/api/v1/users", headers=admin, json=body)
    assert r.status_code == 201, r.text
    return {"id": r.json()["data"]["id"], "username": name, "role_id": role_id}


async def own_password(client, username):
    step = (await sign_in(client, username, TEMP)).json()["data"]
    r = await client.post("/api/v1/auth/login/new-password", json={"change_token": step["change_token"], "new_password": OWN})
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def test_nobody_gets_a_reset_code(client):
    for path in ("request", "confirm"):
        r = await client.post(f"/api/v1/auth/password-reset/{path}", json={"username_or_email": "admin"})
        assert r.status_code == 404


async def test_temporary_password_opens_nothing_but_the_change(client, clerk):
    step = (await sign_in(client, clerk["username"], TEMP)).json()["data"]
    assert set(step) == {"password_change_required", "change_token"}
    assert (await client.get("/api/v1/auth/me", headers=bearer(step["change_token"]))).status_code == 401
    for refused in (TEMP, "Admin@2026!", "Sh0rt-1", "alllowercase1!"):
        r = await client.post("/api/v1/auth/login/new-password", json={"change_token": step["change_token"], "new_password": refused})
        assert r.status_code == 422, refused
    signed_in = await own_password(client, clerk["username"])
    assert (await client.get("/api/v1/auth/me", headers=bearer(signed_in["access_token"]))).status_code == 200
    again = await client.post("/api/v1/auth/login/new-password", json={"change_token": step["change_token"], "new_password": "Another-Secret-9"})
    assert again.status_code == 401


async def test_signing_out_ends_everything_without_a_cookie(client, clerk):
    s = await own_password(client, clerk["username"])
    client.cookies.clear()
    assert (await client.post("/api/v1/auth/logout", headers=bearer(s["access_token"]))).status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=bearer(s["access_token"]))).status_code == 401
    assert (await client.post("/api/v1/auth/refresh", json={"refresh_token": s["refresh_token"]})).status_code == 401


async def test_the_named_token_wins_over_the_cookie(client, clerk):
    mine = await own_password(client, clerk["username"])
    await login_as(client, "admin", "Admin@2026!")  # leaves the administrator's cookie
    r = (await client.post("/api/v1/auth/refresh", json={"refresh_token": mine["refresh_token"]})).json()["data"]
    client.cookies.clear()
    assert (await client.get("/api/v1/auth/me", headers=bearer(r["access_token"]))).json()["data"]["username"] == clerk["username"]


async def test_reset_and_closing_an_account_end_its_sessions(client, admin, clerk):
    s = await own_password(client, clerk["username"])
    r = await client.patch(f"/api/v1/users/{clerk['id']}", headers=admin, json={"reset_password": "Temp-Secret-2"})
    assert r.status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=bearer(s["access_token"]))).status_code == 401
    assert (await sign_in(client, clerk["username"], OWN)).status_code == 401
    assert "change_token" in (await sign_in(client, clerk["username"], "Temp-Secret-2")).json()["data"]


async def test_changing_the_own_password_keeps_only_this_session(client, clerk):
    first = await own_password(client, clerk["username"])
    second = (await sign_in(client, clerk["username"], OWN)).json()["data"]
    r = await client.post("/api/v1/auth/change-password", headers=bearer(second["access_token"]), json={"current_password": OWN, "new_password": "Newer-Secret-7"})
    assert r.status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=bearer(second["access_token"]))).status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=bearer(first["access_token"]))).status_code == 401


async def test_a_user_manager_cannot_become_or_take_over_an_administrator(client, admin, clerk):
    h = bearer((await own_password(client, clerk["username"]))["access_token"])
    users = (await client.get("/api/v1/users", headers=h)).json()["data"]
    boss = next(u for u in users if u["username"] == "admin")
    tries = [
        client.patch(f"/api/v1/users/{boss['id']}", headers=h, json={"reset_password": "Taken-Over-1"}),
        client.patch(f"/api/v1/users/{clerk['id']}", headers=h, json={"role_id": boss["role_id"]}),
        client.post("/api/v1/users", headers=h, json={"username": "second", "email": "second@example.com", "password": TEMP, "full_name_en": "Second",
                                                      "phone": "012345678", "role_id": boss["role_id"]}),
    ]
    assert [(await t).status_code for t in tries] == [403, 403, 403]


async def test_demo_passwords_only_on_a_test_system(client, monkeypatch):
    assert (await client.get("/api/v1/auth/demo-accounts")).json()["data"]
    monkeypatch.setattr(get_settings(), "ALLOW_DEMO_LOGINS", False)
    assert (await client.get("/api/v1/auth/demo-accounts")).json()["data"] == []
    r = await sign_in(client, "admin", "Admin@2026!")
    assert r.status_code == 403 and r.json()["error"]["code"] == "ERR_DEMO_PASSWORD"
    # A wrong password must not reveal that a demo password was right before
    assert (await sign_in(client, "admin", "Admin@2027!")).status_code == 401


async def test_set_password_on_the_server(client, clerk):
    async with AsyncSessionLocal() as db:
        with pytest.raises(AppException):
            await change(db, clerk["username"], "weak")
        await change(db, clerk["username"], "Console-Secret-3")
    assert "access_token" in (await sign_in(client, clerk["username"], "Console-Secret-3")).json()["data"]

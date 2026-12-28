import asyncio
import os
import tempfile
import uuid

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
_folder = tempfile.mkdtemp()
os.environ.update({
    "ALLOW_DEMO_LOGINS": "true", "REQUIRE_MFA": "false", "ENVIRONMENT": "test", "DATA_ENCRYPTION_KEY": "test-only-key", "ACCESS_IMPORT_ENABLED": "true",
    "ERASURE_LEDGER_DIR": os.path.join(_folder, "ledger"), "UPLOAD_DIR": os.path.join(_folder, "uploads"),
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{_tmp_db.name}",
})

if os.environ.get("TEST_DATABASE_URL"):       # every test has its own event loop, and a PostgreSQL connection belongs to one loop
    import sqlalchemy.ext.asyncio as _sa
    from sqlalchemy.pool import NullPool

    _make = _sa.create_async_engine
    _sa.create_async_engine = lambda url, **kw: _make(url, poolclass=NullPool, **{k: v for k, v in kw.items() if not k.startswith("pool") and k != "max_overflow"})

from app.api.v1.auth import _login_attempts  # noqa: E402
from app.core import tenancy  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import AsyncSessionLocal, Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed import seed_initial_data  # noqa: E402
from app.services.seed_users import SEED_USERS  # noqa: E402

API = "/api/v1"
PASSWORDS = {u[0]: u[1] for u in SEED_USERS}


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    if not get_settings().TABLES_READY:       # a fresh PostgreSQL prepared by app.prepare_db: the role of the application may not make tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_initial_data(db)
    yield
    await engine.dispose()
    try:
        os.unlink(_tmp_db.name)
    except OSError:
        pass


@pytest_asyncio.fixture
async def client():
    _login_attempts.clear()  # the tests sign in more often than people do
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


async def login_as(client: AsyncClient, username: str, password: str | None = None) -> str:
    resp = await client.post(f"{API}/auth/login", json={"username": username, "password": password or PASSWORDS[username]})
    assert resp.status_code == 200, resp.text
    assert "access_token" in resp.json()["data"], resp.text
    return resp.json()["data"]["access_token"]


class Person:
    """One signed-in member of staff. Each call checks the status and gives back the data, or the error."""

    def __init__(self, client: AsyncClient, token: str):
        self.client, self.token = client, token

    async def call(self, method: str, path: str, status: int = 200, headers: dict | None = None, **kw):
        r = await self.client.request(method, f"{API}{path}", headers={"Authorization": f"Bearer {self.token}", **(headers or {})}, **kw)
        assert r.status_code == status, f"{method} {path}: {r.status_code} {r.text[:600]}"
        if "json" not in r.headers.get("content-type", ""):
            return r
        body = r.json()
        return body["data"] if r.status_code < 400 else body.get("error", body)

    async def get(self, path: str, status: int = 200, **kw):
        return await self.call("GET", path, status, **kw)

    async def post(self, path: str, body: dict | None = None, status: int = 200, **kw):
        return await self.call("POST", path, status, json=body or {}, **kw)

    async def create(self, path: str, status: int = 201, **fields):
        return await self.post(f"/{path}", fields, status)

    async def patch(self, path: str, row: dict, status: int = 200, **fields):
        return await self.call("PATCH", f"/{path}/{row['id']}", status, json={**fields, "row_version": row["row_version"]})

    async def act(self, path: str, row: dict, action: str, status: int = 200, **parameters):
        """Uses the latest version of the row, as a person does who has just opened it."""
        fresh = await self.get(f"/{path}/{row['id']}") if status < 400 or status in (403, 409, 422, 502) else row
        return await self.post(f"/{path}/{row['id']}/{action}", {"row_version": fresh["row_version"], "parameters": parameters}, status)


@pytest_asyncio.fixture
async def people(client):
    """people("registrar") signs in once per test."""
    known: dict[str, Person] = {}

    async def of(name: str, password: str | None = None) -> Person:
        if name not in known:
            known[name] = Person(client, await login_as(client, name, password))
        return known[name]

    return of


async def home_id() -> uuid.UUID:
    return (await tenancy.all_tenant_ids())[0]


@pytest_asyncio.fixture
async def own_db():
    """Direct look into the records of the first authority."""
    async with tenancy.tenant_session(await home_id()) as db:
        yield db


@pytest_asyncio.fixture
async def office(people):
    """The demo office."""
    policy = await people("policy")
    return next(j for j in await policy.get("/jurisdictions?page_size=100") if j["office_ref"] == "Phnom Penh licensing office")


def unique(prefix: str = "T") -> str:
    return f"{prefix}{uuid.uuid4().hex[:8].upper()}"

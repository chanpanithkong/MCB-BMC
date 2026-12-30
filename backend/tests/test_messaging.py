"""Staff alerts by Telegram, webhook, SMS and email."""
import hashlib
import hmac
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import delete, select, update

from app.api.v1.notifications import notify
from app.core import tenancy
from app.models.auth import AuditLog, Notification
from app.models.messaging import MessageChannel, MessageDelivery
from app.services import messaging
from tests.conftest import PASSWORDS, home_id, login_as

pytestmark = pytest.mark.asyncio
TOKEN = "123456789:" + "x" * 35
TELEGRAM = {"enabled": True, "secret": TOKEN, "config": {"chat_ids": "-1001234567890"}, "categories": ["stock"]}


class Api:
    def __init__(self, client, token, home):
        self.sessions = lambda: tenancy.tenant_session(home)
        self.client, self.headers = client, {"Authorization": f"Bearer {token}"}

    async def call(self, method, path, status=200, json=None):
        r = await self.client.request(method, f"/api/v1{path}", headers=self.headers, json=json)
        assert r.status_code == status, r.text
        return r.json().get("data")

    async def get(self, path):
        return await self.call("GET", path)

    async def post(self, path):
        return await self.call("POST", path)


@pytest_asyncio.fixture
async def api(client, monkeypatch):
    monkeypatch.setitem(messaging.CATEGORIES, "stock", "Low stock")
    monkeypatch.setitem(messaging.CATEGORIES, "payment", "Payments")
    api = Api(client, await login_as(client, "administrator"), await home_id())
    yield api
    async with api.sessions() as db:
        for table in (MessageDelivery, MessageChannel, Notification):
            await db.execute(delete(table))
        await db.commit()


@pytest.fixture
def net(monkeypatch):
    """Records what would leave the server and answers with the chosen status."""
    calls: list[httpx.Request] = []
    state = {"status": 200}

    def answer(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if state["status"] == 0:
            raise httpx.ConnectError(f"cannot reach {request.url}")
        return httpx.Response(state["status"])

    async def resolves(url: str) -> None:
        return None

    monkeypatch.setattr(messaging, "http_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(answer)))
    monkeypatch.setattr(messaging, "_refuse_own_server", resolves)
    return calls, state


async def alert(api, category="stock", **extra):
    async with api.sessions() as db:
        await notify(db, category=category, title="Low stock: Beans", message="100 g left", **extra)
        await db.commit()


async def log(api):
    async with api.sessions() as db:
        return (await db.execute(select(MessageDelivery).order_by(MessageDelivery.created_at))).scalars().all()


async def test_alert_goes_out_once_and_only_new_ones(api, net):
    calls, _ = net
    await alert(api)
    await api.call("PUT", "/settings/message-channels/telegram", json=TELEGRAM)
    assert await messaging.run_messaging() == 0, "alerts from before are not sent"
    await alert(api)
    await alert(api, category="payment")
    assert await messaging.run_messaging() == 1
    assert await messaging.run_messaging() == 0
    assert len(calls) == 1 and str(calls[0].url) == f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    assert json.loads(calls[0].content)["chat_id"] == "-1001234567890"
    assert [m.status for m in await log(api)] == ["sent"]


async def test_key_is_encrypted_and_never_shown(api, net):
    saved = await api.call("PUT", "/settings/message-channels/telegram", json=TELEGRAM)
    assert saved["has_secret"] is True
    assert TOKEN not in json.dumps(await api.get("/settings/message-channels"))
    async with api.sessions() as db:
        logged = (await db.execute(select(AuditLog.new_values).where(AuditLog.entity_type == "MessageChannel"))).scalars().all()
        assert logged and TOKEN not in json.dumps(logged)
        assert TOKEN not in (await db.execute(select(MessageChannel.secret_encrypted))).scalar_one()


async def test_failed_message_is_retried_then_given_up(api, net):
    calls, state = net
    state["status"] = 0
    await api.call("PUT", "/settings/message-channels/telegram", json=TELEGRAM)
    await alert(api)
    now = datetime.now(timezone.utc)
    for _ in range(8):
        await messaging.run_messaging(now)
        now += timedelta(hours=2)
    message = (await log(api))[0]
    assert len(calls) == 5 and message.status == "failed"
    assert TOKEN not in message.error
    # A refused key is not tried again
    state["status"] = 401
    await alert(api)
    await messaging.run_messaging()
    assert (await log(api))[-1].status == "failed" and len(calls) == 6


async def test_interrupted_message_is_reported_not_repeated(api, net):
    calls, _ = net
    await api.call("PUT", "/settings/message-channels/telegram", json=TELEGRAM)
    await alert(api)
    await messaging.run_messaging()
    async with api.sessions() as db:
        await db.execute(update(MessageDelivery).values(status="sending", updated_at=datetime.now(timezone.utc) - timedelta(hours=1)))
        await db.commit()
    await messaging.run_messaging()
    assert (await log(api))[0].status == "failed" and len(calls) == 1


async def test_webhook_is_signed(api, net):
    calls, _ = net
    key = "a-long-signing-key"
    await api.call("PUT", "/settings/message-channels/webhook", json={"enabled": True, "secret": key, "config": {"url": "https://hooks.example.com/alerts"}})
    result = await api.post("/settings/message-channels/webhook/test")
    assert result[0]["status"] == "sent"
    sent = calls[0]
    expected = hmac.new(key.encode(), sent.headers["X-App-Timestamp"].encode() + b"." + sent.content, hashlib.sha256).hexdigest()
    assert sent.headers["X-App-Signature"] == f"sha256={expected}"
    # The key stays with the address it was entered for
    await api.call("PUT", "/settings/message-channels/webhook", status=422, json={"enabled": True, "config": {"url": "https://other.example.com/"}})


@pytest.mark.parametrize("url", ["http://127.0.0.1:8000/x", "http://localhost/x", "http://169.254.169.254/latest", "http://[::1]/x", "http://[::ffff:127.0.0.1]/x"])
async def test_webhook_cannot_reach_the_server_itself(url):
    with pytest.raises(messaging.DeliveryError):
        await messaging._refuse_own_server(url)


async def test_sms_by_twilio_and_by_gateway(api, net):
    calls, _ = net
    sid = "AC" + "0" * 32
    numbers = "+85512345678, +85598765432"
    await api.call("PUT", "/settings/message-channels/sms", json={"enabled": True, "secret": "k" * 32, "config": {"provider": "twilio", "account_sid": sid, "sender": "+15005550006", "to_numbers": numbers}})
    assert [r["status"] for r in await api.post("/settings/message-channels/sms/test")] == ["sent", "sent"]
    assert sid in str(calls[0].url) and b"To=%2B85512345678" in calls[0].content
    await api.call(
        "PUT", "/settings/message-channels/sms",
        json={"enabled": True, "secret": "gateway-key", "config": {"provider": "http", "url": "https://sms.example.com/send", "to_numbers": "+85512345678", "text_field": "content"}},
    )
    await api.post("/settings/message-channels/sms/test")
    assert calls[-1].headers["Authorization"] == "Bearer gateway-key" and "content" in json.loads(calls[-1].content)


async def test_email(api, monkeypatch):
    mails = []
    monkeypatch.setattr(messaging, "_smtp_send", lambda config, secret, mail: mails.append((config, secret, mail)))
    config = {"host": "smtp.example.com", "port": 587, "security": "starttls", "username": "app", "from_address": "app@example.com", "recipients": "a@example.com, b@example.com"}
    await api.call("PUT", "/settings/message-channels/email", json={"enabled": True, "secret": "pw", "config": config})
    await api.post("/settings/message-channels/email/test")
    assert [m[2]["To"] for m in mails] == ["a@example.com", "b@example.com"] and mails[0][1] == "pw"
    await api.call("PUT", "/settings/message-channels/email", status=422, json={"enabled": True, "secret": "pw", "config": config | {"security": "none"}})


async def test_nothing_leaves_a_restored_copy(api, net, monkeypatch):
    calls, _ = net
    await api.call("PUT", "/settings/message-channels/telegram", json=TELEGRAM)
    await alert(api)
    monkeypatch.setattr(messaging.settings, "MESSAGING_ENABLED", False)
    assert await messaging.run_messaging() == 0
    assert (await api.post("/settings/message-channels/telegram/test"))[0]["status"] == "failed"
    assert calls == []


async def test_settings_need_the_update_permission(client, api, net):
    other = Api(client, await login_as(client, "registrar", PASSWORDS["registrar"]), None)
    for method, path in (("GET", "message-channels"), ("PUT", "message-channels/telegram"), ("POST", "message-channels/telegram/test"), ("GET", "message-deliveries")):
        await other.call(method, f"/settings/{path}", 403, TELEGRAM)


@pytest.mark.parametrize("kind,config", [
    ("telegram", {"chat_ids": "my group"}), ("webhook", {"url": "ftp://x"}), ("sms", {"provider": "twilio", "to_numbers": "012345678"}),
    ("email", {"host": "smtp.example.com", "from_address": "app", "recipients": "a@example.com"}),
])
async def test_typing_errors_are_refused(api, kind, config):
    await api.call("PUT", f"/settings/message-channels/{kind}", status=422, json={"enabled": False, "config": config})


async def test_every_kind_of_alert_has_a_plain_label_with_khmer():
    khmer = json.loads((Path(__file__).parents[2] / "frontend/src/lib/locales/km.json").read_text(encoding="utf-8"))
    labels = {k: v for k, v in messaging.CATEGORIES.items() if k in messaging.DEFAULT_CATEGORIES}
    assert labels and all(isinstance(v, str) and khmer.get(v) for v in labels.values()), labels

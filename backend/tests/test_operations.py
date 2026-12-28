"""M16 Enterprise operations (TS-076 to TS-080)."""
import json
import time
import uuid
from datetime import timedelta

import httpx
import jwt
import pytest
import pytest_asyncio
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm
from sqlalchemy import delete, func, select, update

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.auth import Notification, Tenant, User, UserSession
from app.models.base import utc_now
from app.models.licensing import NumberSeries
from app.models.operations import IncidentRecord, RecoveryRun, ServiceSite
from app.models.oversight import Event
from app.models.privacy import ResidencyRule
from app.resources.operations import check_data_regions
from app.services import messaging
from app.services.writer import renew_lease, reserve_number, writer_problem
from tests.conftest import API, PASSWORDS, Person, login_as, unique
from tests.test_access import OWN, new_person

pytestmark = pytest.mark.asyncio


@pytest.fixture
def idp(monkeypatch):
    """Two identity providers that exist only in this test."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    world = {"subject": "", "email": "same@example.org", "nonce": "", "groups": ["licensing"]}

    def answer(request: httpx.Request) -> httpx.Response:
        issuer = f"https://{request.url.host}"
        if request.url.path.endswith("openid-configuration"):
            return httpx.Response(200, json={"issuer": issuer, "authorization_endpoint": f"{issuer}/authorize", "token_endpoint": f"{issuer}/token", "jwks_uri": f"{issuer}/keys"})
        if request.url.path == "/keys":
            return httpx.Response(200, json={"keys": [{**json.loads(RSAAlgorithm.to_jwk(key.public_key())), "kid": "k1", "alg": "RS256", "use": "sig"}]})
        now = int(time.time())
        claims = {"iss": issuer, "aud": "mbl", "sub": world["subject"], "email": world["email"], "nonce": world["nonce"], "iat": now, "exp": now + 300, "groups": world["groups"]}
        return httpx.Response(200, json={"id_token": jwt.encode(claims, key, algorithm="RS256", headers={"kid": "k1"})})

    async def resolves(url: str) -> None:
        return None

    monkeypatch.setattr(messaging, "http_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(answer)))
    monkeypatch.setattr(messaging, "_refuse_own_server", resolves)
    return world


async def sso_login(client, provider, idp, subject, status=200):
    idp["subject"] = subject
    url = httpx.URL((await client.post(f"{API}/auth/sso/{provider['id']}/start")).json()["data"]["url"])
    assert url.params["code_challenge_method"] == "S256" and "verifier" not in str(url)
    idp["nonce"] = url.params["nonce"]
    r = await client.post(f"{API}/auth/sso/finish", json={"code": "abc", "state": url.params["state"]})
    assert r.status_code == status, r.text
    return r.json()


async def test_ac151_ac152_the_subject_decides_and_sso_cannot_approve(people, idp, own_db):
    operations = await people("operations")
    first = await operations.create("identity-providers", issuer=f"https://{unique('a').lower()}.example.org", client_ref="mbl", allowed_groups=["licensing"])
    second = await operations.create("identity-providers", issuer=f"https://{unique('b').lower()}.example.org", client_ref="mbl")
    for p in (first, second):
        await operations.act("identity-providers", p, "connect")
    approver_id = str(await own_db.scalar(select(User.id).where(User.username == "approver")))
    await operations.act("identity-providers", first, "link", subject_ref="S-1", user_id=approver_id)
    before = await own_db.scalar(select(func.count(UserSession.id)))
    refused = await sso_login(operations.client, second, idp, "S-2", 403)
    assert refused["error"]["code"] == "SSO_DENIED" and await own_db.scalar(select(func.count(UserSession.id))) == before
    idp["groups"] = ["other"]
    await sso_login(operations.client, first, idp, "S-1", 403)
    idp["groups"] = ["licensing"]
    done = await sso_login(operations.client, first, idp, "S-1")
    person = Person(operations.client, done["data"]["access_token"])
    me = await person.get("/auth/me")
    assert me["username"] == "approver" and me["assurance"] == 1 and me["step_up_needed"]
    draft = next(p for p in await person.get("/policy-versions?state=DRAFT&page_size=100"))
    assert (await person.act("policy-versions", draft, "ratify", 403))["code"] == "STEP_UP_REQUIRED"
    # Somebody else's answer cannot be used here
    r = await operations.client.post(f"{API}/auth/sso/finish", json={"code": "abc", "state": "made-up-state"})
    assert r.status_code == 401


async def test_ac153_ac154_a_departure_wins_over_a_late_grant(people, own_db):
    operations = await people("operations")
    row, person = await new_person(people, "ANALYST")
    other = Person(person.client, await login_as(person.client, row["username"], OWN))
    provider = (await operations.get("/identity-providers?q=identity.example.org"))[0]
    subject = unique("S")

    async def event(kind, number):
        return await operations.create("provisioning-events", identity_provider_id=provider["id"], subject_ref=subject, user_id=row["id"], change_kind=kind, event_seq=number, external_ref=unique("evt"))

    late, leave = await event("GRANT", 41), await event("SUSPEND", 42)
    done = await operations.act("provisioning-events", leave, "apply")
    assert done["outcome"]["sessions_ended"] == 2 and done["outcome"]["grants_ended"] == 1
    await person.get("/auth/me", 401)
    await other.get("/reports/RPT-02?format=csv", 401)
    again = await operations.act("provisioning-events", late, "apply")
    assert again["state"] == "SUPPRESSED"
    assert (await own_db.execute(select(User.is_active).where(User.id == uuid.UUID(row["id"])))).scalar_one() is False


@pytest_asyncio.fixture
async def sites(own_db, monkeypatch):
    """The two demo sites as they were seeded, whatever a test does to them."""
    monkeypatch.setattr(get_settings(), "SERVICE_REGION", "KH-PNH")

    async def reset():
        await own_db.rollback()
        await own_db.execute(delete(ServiceSite).where(ServiceSite.region_code.not_in(["KH-PNH", "KH-SHV"])))
        await own_db.execute(update(ServiceSite).where(ServiceSite.region_code == "KH-PNH").values(site_role="PRIMARY", fence_epoch=1, writer_lease_until=utc_now() + timedelta(minutes=15), promotion_requested_by=None))
        await own_db.execute(update(ServiceSite).where(ServiceSite.region_code == "KH-SHV").values(site_role="STANDBY", fence_epoch=0, writer_lease_until=None, promotion_requested_by=None))
        await own_db.execute(update(Tenant).values(read_only=False))
        await own_db.commit()

    await reset()
    yield {s.region_code: str(s.id) for s in (await own_db.execute(select(ServiceSite))).scalars()}
    await reset()


async def test_ac155_ac156_one_writer_and_no_number_without_one(people, own_db, sites, monkeypatch):
    operations, second = await people("operations"), await people("operations2")
    series = (await own_db.execute(select(NumberSeries).where(NumberSeries.last_value == 114).limit(1))).scalar_one()
    number_series = series.id
    assert await reserve_number(own_db, number_series) == 115
    await own_db.rollback()
    site = await operations.get(f"/service-sites/{sites['KH-SHV']}")
    assert (await second.act("service-sites", site, "promote-site", 409, expected_epoch=1))["code"] == "PROMOTION_NOT_REQUESTED"
    await operations.act("service-sites", site, "request-promotion", reason="Drill")
    await operations.act("service-sites", site, "promote-site", 403, expected_epoch=1)
    assert (await second.act("service-sites", site, "promote-site", 409, expected_epoch=1))["code"] == "WRITER_ACTIVE"
    done = await second.act("service-sites", site, "promote-site", expected_epoch=1, old_writer_stopped=True)
    assert done["site_role"] == "PRIMARY" and done["fence_epoch"] == 2
    # A second promotion that still looks at the old state loses
    old = await operations.get(f"/service-sites/{sites['KH-PNH']}")
    assert old["site_role"] == "FENCED"
    await operations.act("service-sites", old, "request-promotion", reason="Partition")
    assert (await second.act("service-sites", old, "promote-site", 409, expected_epoch=1))["code"] == "STALE_EPOCH"
    # The old site refuses, the new one writes
    with pytest.raises(AppException) as refused:
        await reserve_number(own_db, number_series)
    assert refused.value.status_code == 503 and not await renew_lease(own_db)
    own_db.expunge_all()
    assert await own_db.scalar(select(NumberSeries.last_value).where(NumberSeries.id == number_series)) == 114
    monkeypatch.setattr(get_settings(), "SERVICE_REGION", "KH-SHV")
    assert await writer_problem(own_db) is None


async def test_ac144_no_promotion_into_a_refused_region(people, own_db, sites):
    operations, second = await people("operations"), await people("operations2")
    rule = (await own_db.execute(select(ResidencyRule).where(ResidencyRule.dataset_type == "primary", ResidencyRule.state == "ENFORCED").limit(1))).scalar_one()
    site = ServiceSite(region_code="R2", site_role="STANDBY", residency_rule_id=rule.id, health_at=utc_now(), fence_epoch=0, state="ACTIVE")
    own_db.add(site)
    await own_db.commit()
    row = await operations.get(f"/service-sites/{site.id}")
    await operations.act("service-sites", row, "request-promotion", reason="Only R2 answers")
    error = await second.act("service-sites", row, "promote-site", 403, expected_epoch=1, old_writer_stopped=True)
    assert error["code"] == "REGION_DENIED"
    own_db.expunge_all()
    assert (await own_db.get(ServiceSite, uuid.UUID(sites["KH-PNH"]))).site_role == "PRIMARY"
    assert "R2" in str((await own_db.execute(select(Event.details).where(Event.event_type == "residency.denied").order_by(Event.seq_no.desc()).limit(1))).scalar_one())
    assert (await operations.create("service-sites", 403, region_code="R3", site_role="STANDBY", residency_rule_id=str(rule.id)))["code"] == "REGION_DENIED"


async def test_ac157_read_only_until_the_lost_number_is_settled(people, own_db, sites):
    operations, second, registrar = await people("operations"), await people("operations2"), await people("registrar")
    series = (await own_db.execute(select(NumberSeries).where(NumberSeries.last_value == 114).limit(1))).scalar_one()
    number_series = series.id
    run = await operations.create("recovery-runs", service_site_id=sites["KH-PNH"], checkpoint_ref="Backup of 02:00", evidence_ref="Signed receipt", evidence=[f"series:{number_series}=115"])
    detail = await operations.get(f"/recovery-runs/{run['id']}")
    assert detail["extra"]["read_only"] and detail["extra"]["differences"][0]["expected"] == "115" and detail["extra"]["differences"][0]["restored"] == "114"
    assert (await registrar.create("provinces", 503, branch_code=unique("0"), name_kh="ក", name_en="A"))["code"] == "WRITER_UNAVAILABLE"
    with pytest.raises(AppException):
        await reserve_number(own_db, number_series)
    await own_db.rollback()
    await operations.act("recovery-runs", run, "reconcile", 403)
    still = await second.act("recovery-runs", run, "reconcile")
    assert still["state"] == "DIFFERENCES" and still["extra"]["read_only"]
    done = await second.act("recovery-runs", run, "reconcile", accept_series=True)
    assert done["state"] == "RECONCILED" and not done["extra"]["read_only"]
    own_db.expunge_all()
    assert await reserve_number(own_db, number_series) == 116
    await own_db.rollback()
    await own_db.execute(update(NumberSeries).where(NumberSeries.id == number_series).values(last_value=114))
    await own_db.execute(delete(RecoveryRun).where(RecoveryRun.id == uuid.UUID(run["id"])))
    await own_db.commit()
    await registrar.create("provinces", branch_code=unique("0"), name_kh="ក", name_en="A")


async def test_ac159_ac160_an_incident_alerts_without_names_and_closes_with_a_review(people, own_db):
    operations, second = await people("operations"), await people("operations2")
    now = utc_now()
    row = await operations.create("incident-records", title="Letter of Keo Vichea shown to authority B", severity="CRITICAL", detected_at=(now - timedelta(hours=1)).isoformat(), owner_ref="operations", review_due_at=(now + timedelta(days=2)).isoformat())
    await operations.act("incident-records", row, "escalate")
    notes = (await own_db.execute(select(Notification).where(Notification.message.contains(row["id"][:8])))).scalars().all()
    assert notes and not any("Keo" in n.title + n.message for n in notes)
    end = dict(rationale="Wrong link", contained_at=(now - timedelta(minutes=30)).isoformat(), evidence_ref="LOG-7", notification="LEGAL_REVIEW")
    await operations.act("incident-records", row, "close", 403, **end)
    assert (await second.act("incident-records", row, "close", 422, **{**end, "rationale": None}))["code"] == "ERR_VALIDATION_FAILED"
    done = await second.act("incident-records", row, "close", **end)
    assert done["state"] == "CLOSED" and done["extra"]["timeline"][-1]["what"] == "CLOSED" and done["contained_at"]


async def test_the_daily_check_opens_one_incident_for_data_in_the_wrong_place(own_db, monkeypatch):
    monkeypatch.setattr(get_settings(), "DATA_REGIONS", {"backups": "US-EAST", "primary": "KH-PNH"})
    assert await check_data_regions(own_db) == 1 and await check_data_regions(own_db) == 0
    assert await own_db.scalar(select(func.count(IncidentRecord.id)).where(IncidentRecord.title.contains("US-EAST"))) == 1
    await own_db.rollback()

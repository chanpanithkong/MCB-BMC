"""M13 Jurisdiction policies (TS-061 to TS-065)."""
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.models.base import utc_now
from app.models.licensing import Application, Customer, NumberSeries, OperationYear, Store
from app.models.oversight import Event
from tests.conftest import unique
from tests.test_foundation import second_authority

pytestmark = pytest.mark.asyncio


async def new_office(people, languages=("en",)):
    policy = await people("policy")
    return await policy.create("jurisdictions", country_code="KH", office_ref=unique("Office "), time_zone="Asia/Phnom_Penh", official_languages=list(languages), weekend_days=[5, 6], privacy_response_days=3)


async def version(people, office, starts, ends=None, rule="RECHECK", documents=("IDENTITY",), ratify=True, **action):
    policy, approver = await people("policy"), await people("approver")
    row = await policy.create("policy-versions", jurisdiction_id=office["id"], licence_scope="MONEY_CHANGER", effective_at=starts, ends_at=ends, transition_rule=rule, evidence_ref="Legal review")
    cls = await policy.create("licence-classes", policy_version_id=row["id"], class_code="A", activity_codes=["CASH_EXCHANGE"], valid_months=12, renewal_days=30, document_set=list(documents))
    await policy.act("licence-classes", cls, "validate")
    if ratify:
        await approver.act("policy-versions", row, "ratify", **action)
    return row, cls


async def test_ac121_ac122_two_offices_of_one_country_stay_apart(people, own_db):
    policy = await people("policy")
    office = await new_office(people)
    error = await policy.act("jurisdictions", office, "activate", 409)
    assert error["code"] == "GATES_OPEN" and any(g["open"] for g in error["details"]["gates"])
    # The office with everything in place opens, and only its own authority finds it
    ready = next(j for j in await policy.get("/jurisdictions?page_size=100") if j["office_ref"] == "Phnom Penh licensing office")
    assert all(not g["open"] for g in (await policy.get(f"/jurisdictions/{ready['id']}"))["extra"]["gates"])
    _, other = await second_authority(people)
    role = next(r for r in await other.get("/roles?page_size=100") if r["code"] == "ADMINISTRATOR")
    await other.patch("roles", role, rights={"iam": "VCUM", "jur": "VCUM"})
    theirs = await other.create("jurisdictions", country_code="KH", office_ref="Phnom Penh licensing office", time_zone="Asia/Phnom_Penh", official_languages=["en"], weekend_days=[5, 6], privacy_response_days=3)
    assert [j["id"] for j in await other.get("/jurisdictions")] == [theirs["id"]]
    assert theirs["id"] not in {j["id"] for j in await policy.get("/jurisdictions?page_size=100")}
    # The language of the screen changes nothing about the authority
    before = (await policy.get("/auth/me"))["tenant"]
    await policy.call("PATCH", "/auth/me/language", json={"preferred_lang": "km"})
    me = await policy.get("/auth/me")
    assert me["preferred_lang"] == "km" and me["tenant"] == before
    await policy.call("PATCH", "/auth/me/language", json={"preferred_lang": "en"})


async def test_ac123_exactly_one_version_at_midnight(people):
    office, policy, approver = await new_office(people), await people("policy"), await people("approver")
    midnight = "2027-01-01T00:00:00+07:00"
    v1, _ = await version(people, office, "2026-01-01T00:00:00+07:00", midnight)
    v2, _ = await version(people, office, midnight)
    async def at(moment):
        return (await policy.get("/policy-versions/resolve", params={"jurisdiction_id": office["id"], "at": moment}))["version_no"]
    assert await at("2026-12-31T23:59:59+07:00") == 1 and await at(midnight) == 2
    v3, _ = await version(people, office, "2026-06-01T00:00:00+07:00", ratify=False)
    error = await approver.act("policy-versions", v3, "ratify", 409)
    assert error["code"] == "POLICY_OVERLAP" and {v["version_no"] for v in error["details"]["versions"]} == {1, 2}
    # Ratified text is closed; its author cannot ratify
    assert (await policy.patch("policy-versions", await policy.get(f"/policy-versions/{v1['id']}"), 409, evidence_ref="x"))["code"] == "INVALID_STATE"
    await policy.act("policy-versions", v3, "ratify", 403)


async def test_ac125_ac126_renewal_window_and_activities(people):
    office, policy = await new_office(people), await people("policy")
    _, cls = await version(people, office, "2026-01-01T00:00:00+07:00")
    early = await policy.act("licence-classes", cls, "check-renewal", expires_on="2027-12-31", on="2027-11-30")
    opened = await policy.act("licence-classes", cls, "check-renewal", expires_on="2027-12-31", on="2027-12-01")
    assert early["outcome"]["window"]["result"] == "EARLY" and opened["outcome"]["window"]["result"] == "ELIGIBLE" and opened["outcome"]["automatic"]
    changed = (await policy.act("licence-classes", cls, "check-renewal", expires_on="2027-12-31", on="2027-12-01", present_activities=["CASH_EXCHANGE"], wanted_activities=["CASH_EXCHANGE", "REMITTANCE"]))["outcome"]
    assert changed["activities"]["added"] == ["REMITTANCE"] and changed["activities"]["supervisor_review"] and not changed["automatic"]


async def test_ac127_ac128_trees_of_two_and_four_levels(people):
    policy = await people("policy")
    for depth in (2, 4):
        office, parent = await new_office(people), None
        for level in range(1, depth + 1):
            parent = await policy.create("territories", jurisdiction_id=office["id"], parent_id=parent and parent["id"], local_code=str(level), localized_labels={"en": f"Level {level}"}, reporting_level=level == 1)
        done = (await policy.act("territories", parent, "resolve"))["outcome"]
        assert len(done["path"]) == depth and done["reporting_ancestor"] == "1"
    top = (await policy.get(f"/territories?jurisdiction_id={office['id']}&page_size=10"))
    first = next(t for t in top if t["level_no"] == 1)
    error = await policy.patch("territories", first, 422, parent_id=parent["id"])
    assert error["code"] == "TERRITORY_CYCLE" and (await policy.get(f"/territories/{first['id']}"))["parent_id"] is None


async def test_ac124_ac129_ac130_a_pending_case_meets_a_new_policy(people, own_db):
    intake, approver = await people("intake"), await people("approver")
    now = utc_now()

    async def case_under(rule):
        office = await new_office(people)
        change = now - timedelta(hours=1)
        v1, a1 = await version(people, office, (now - timedelta(days=30)).isoformat(), change.isoformat())
        await version(people, office, change.isoformat(), rule=rule, documents=("IDENTITY", "TAX_CERTIFICATE"))
        year = OperationYear(jurisdiction_id=uuid.UUID(office["id"]), year_value=unique("Y")[:4], opens_on=now.date(), closes_on=now.date() + timedelta(days=300), state="OPEN")
        own_db.add(year)
        await own_db.flush()
        own_db.add(NumberSeries(jurisdiction_id=uuid.UUID(office["id"]), operation_year_id=year.id, prefix="", last_value=7, state="OPEN"))
        application = Application(customer_id=(await own_db.execute(select(Customer.id).limit(1))).scalar_one(), store_id=(await own_db.execute(select(Store.id).limit(1))).scalar_one(), operation_year_id=year.id, request_kind="NEW", submitted_at=now - timedelta(days=5), state="SUBMITTED")
        own_db.add(application)
        await own_db.commit()
        row = await intake.create("case-policies", application_id=str(application.id), licence_class_id=a1["id"])
        bound = await intake.act("case-policies", row, "bind")
        assert bound["outcome"]["version_no"] == 1 and bound["policy_version_id"] == v1["id"]
        return row, year

    row, year = await case_under("RECHECK")
    error = await approver.act("case-policies", row, "recheck", 409, stage="ISSUE")
    assert error["code"] == "POLICY_REVIEW_REQUIRED" and error["details"]["new_requirements"] == ["TAX_CERTIFICATE"]
    after = await approver.get(f"/case-policies/{row['id']}")
    assert after["state"] == "REVIEW_REQUIRED" and after["review_items"] == ["TAX_CERTIFICATE"] and after["extra"]["submitted_version"] == 1
    own_db.expunge_all()
    assert await own_db.scalar(select(NumberSeries.last_value).where(NumberSeries.operation_year_id == year.id)) == 7

    row, _ = await case_under("PRESERVE")
    assert (await approver.act("case-policies", row, "recheck", 422, stage="DECISION"))["code"] == "BASIS_REQUIRED"
    kept = await approver.act("case-policies", row, "recheck", stage="DECISION", basis="Submitted before the change")
    assert kept["state"] == "CONFIRMED" and kept["extra"]["submitted_version"] == 1
    event = (await own_db.execute(select(Event).where(Event.event_type == "case_policy.preserved", Event.object_ref == f"case_policies:{row['id']}"))).scalar_one()
    assert event.details["original_version"] == 1 and event.details["clause"] == "PRESERVE" and event.details["officer"] == "approver"


async def test_policy_coverage_report_names_a_gap(people):
    office = await new_office(people)
    policy = await people("policy")
    await version(people, office, "2090-01-01T00:00:00Z")
    rows = (await policy.get("/reports/RPT-16"))["rows"]
    assert [r for r in rows if r[0] == office["office_ref"]][0][-1] == "0 active"
    assert [r for r in rows if r[0] == "Phnom Penh licensing office"][0][-1] == ""

"""M15 Privacy and data governance (TS-071 to TS-075)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select

from app.models.auth import Notification
from app.models.base import as_utc, utc_now
from app.models.licensing import Customer, Identity, LetterSnapshot
from app.models.oversight import Event
from app.models.privacy import DocumentAmendment
from app.resources.privacy import reapply_erasures
from app.services.policy import business_deadline
from tests.conftest import API, home_id, unique
from tests.test_oversight import old_letter, rule_in_force

pytestmark = pytest.mark.asyncio


async def applicant(db, name="Sample"):
    row = Customer(family_kh="គំរូ", given_kh="ក", family_en=name, given_en="Person", phone="099 111 222", state="VERIFIED")
    db.add(row)
    await db.commit()
    return row


async def decided(people, office, customer_id, kind):
    privacy = await people("privacy")
    case = await privacy.create("privacy-cases", customer_id=str(customer_id), jurisdiction_id=office["id"], request_type=kind)
    await privacy.act("privacy-cases", case, "review", step="VERIFY", evidence="Identity card")
    return await privacy.act("privacy-cases", case, "review", step="DECIDE", decision_ref="PD-9")


async def test_ac141_ac142_a_field_without_a_purpose_does_not_exist(people, office):
    privacy = await people("privacy")
    assert "ethnicity" not in {f["field"] for f in (await privacy.get(f"/data-policies/intake-schema?jurisdiction_id={office['id']}"))["fields"]}
    body = dict(jurisdiction_id=office["id"], purpose_code=unique("P"), field_scope=["ethnicity"], allowed_roles=["REVIEWER"], retention_trigger="COLLECTED", duration_days=30)
    row = await privacy.create("data-policies", **body)
    assert (await privacy.act("data-policies", row, "publish", 422))["code"] == "BASIS_REQUIRED"
    row = await privacy.create("data-policies", **{**body, "purpose_code": unique("P"), "basis_ref": "Law", "field_scope": ["phone"], "required_fields": ["passport_no"]})
    assert (await privacy.act("data-policies", row, "publish", 409))["code"] == "REQUIRED_FIELD_NOT_APPROVED"
    assert "ethnicity" not in {f["field"] for f in (await privacy.get(f"/data-policies/intake-schema?jurisdiction_id={office['id']}"))["fields"]}
    assert "ethnicity" not in Customer.__table__.columns


async def test_ac143_a_refused_region_is_reported(people, own_db):
    privacy = await people("privacy")
    rule = next(r for r in await privacy.get("/residency-rules?state=ENFORCED&page_size=100") if r["dataset_type"] == "backups")
    error = await privacy.act("residency-rules", rule, "check", 403, region="R2")
    assert error["code"] == "REGION_DENIED"
    assert await own_db.scalar(select(func.count(Event.id)).where(Event.event_type == "residency.denied"))
    note = (await own_db.execute(select(Notification).where(Notification.title == "Data location refused", Notification.message.contains(rule["id"][:8])).limit(1))).scalars().first()
    assert note and "R2" in note.message
    assert (await privacy.act("residency-rules", rule, "check", region="KH-SHV"))["outcome"]["permitted"]


async def test_ac145_three_business_days_after_a_friday():
    zone = ZoneInfo("Asia/Phnom_Penh")
    end = business_deadline(datetime(2027, 3, 5, 10, tzinfo=zone), 3, zone, [5, 6], [])
    assert end.astimezone(zone).strftime("%A %d %B %H:%M:%S") == "Wednesday 10 March 23:59:59"


async def test_ac146_a_correction_stays_beside_the_letter(people, office, own_db):
    person = await applicant(own_db)
    letter, sealed = await old_letter(own_db, 10, person)
    privacy = await people("privacy")
    case = await privacy.create("privacy-cases", customer_id=str(person.id), jurisdiction_id=office["id"], request_type="CORRECTION")
    # Before the person has proven who they are, the list does not say whose file it is
    assert "Sample" not in str(await privacy.get(f"/privacy-cases?q={case['id']}"))
    assert (await privacy.act("privacy-cases", case, "review", 409, step="DECIDE", decision_ref="x"))["code"] == "INVALID_STATE"
    await privacy.act("privacy-cases", case, "review", step="VERIFY", evidence="Passport")
    await privacy.act("privacy-cases", case, "review", step="DECIDE", decision_ref="PD-7", letter_snapshot_id=str(sealed.id), correction="Sample Persen")
    amendment = (await own_db.execute(select(DocumentAmendment).where(DocumentAmendment.letter_snapshot_id == sealed.id))).scalar_one()
    own_db.expunge_all()
    after = await own_db.get(LetterSnapshot, sealed.id)
    assert amendment.original_digest == after.digest == sealed.digest and after.payload_json == {"letter_no": letter.letter_no}


async def test_ac147_ac148_only_the_applicant_and_only_once(people, office, own_db):
    person = await applicant(own_db)
    case = await decided(people, office, person.id, "ACCESS")
    privacy, second = await people("privacy"), await people("privacy2")
    row = await privacy.create("disclosures", privacy_case_id=case["id"], purpose_code="LICENSING", recipient_ref="Applicant", requested_fields=["family_en", "phone", "witness_name", "witness_phone", "ethnicity"])
    manifest = (await privacy.get(f"/disclosures/{row['id']}"))["extra"]["manifest"]
    assert manifest["fields"] == ["family_en", "phone"] and {w["field"]: w["reason"] for w in manifest["withheld"]}["witness_name"] == "OTHER_PERSON"
    await privacy.act("disclosures", row, "release-data", 403)
    done = await second.act("disclosures", row, "release-data")
    token = done["outcome"]["private"]["collect_token"]
    assert token not in str(await second.get(f"/disclosures/{row['id']}"))
    first = await privacy.client.post(f"{API}/disclosures/collect", json={"token": token})
    assert first.status_code == 200 and first.json()["data"]["fields"] == {"family_en": "Sample", "phone": "099 111 222"}
    again = await privacy.client.post(f"{API}/disclosures/collect", json={"token": token})
    assert again.status_code == 410 and "Sample" not in again.text
    assert await own_db.scalar(select(func.count(Event.id)).where(Event.event_type == "disclosures.denied", Event.object_ref == f"disclosures:{row['id']}")) == 1
    assert (await privacy.client.post(f"{API}/disclosures/collect", json={"token": "x" * 43})).status_code == 404


async def test_ac149_ac150_erase_one_defer_one_and_again_after_a_restore(people, office, own_db):
    await rule_in_force(people, own_db, 4000)
    person = await applicant(own_db, unique("Erase"))
    name = person.family_en
    free, free_sealed = await old_letter(own_db, 5000, person)
    held, held_sealed = await old_letter(own_db, 5000, person)
    case = await decided(people, office, person.id, "ERASURE")
    privacy, second, auditor = await people("privacy"), await people("privacy2"), await people("auditor")
    job = await privacy.create("erasure-jobs", privacy_case_id=case["id"], scheduled_at=utc_now().isoformat(), object_refs=[f"letter_snapshots:{free_sealed.id}", f"letter_snapshots:{held_sealed.id}"])
    hold = await auditor.create("holds", letter_id=str(held.id), reason="Question", starts_on=str(utc_now().date() - timedelta(days=1)))
    await auditor.act("holds", hold, "place")
    await privacy.act("erasure-jobs", job, "execute", 403)
    done = await second.act("erasure-jobs", job, "execute")
    assert done["state"] == "PARTIAL" and done["hold_id"] == hold["id"] and [m["result"] for m in done["extra"]["manifest"]] == ["REMOVED", "DEFERRED"]
    # The person: erased, then a backup from before comes back
    await auditor.act("holds", hold, "release", reason="Answered")
    job = await privacy.create("erasure-jobs", privacy_case_id=case["id"], scheduled_at=utc_now().isoformat(), object_refs=[f"customers:{person.id}"])
    assert (await second.act("erasure-jobs", job, "execute"))["state"] == "EXECUTED"
    own_db.expunge_all()
    row = await own_db.get(Customer, person.id)
    assert row.family_en is None and not await own_db.scalar(select(func.count(Identity.id)).where(Identity.customer_id == person.id))
    row.family_en, row.erased_at = name, None
    await own_db.commit()
    assert await reapply_erasures(own_db, await home_id()) >= 1
    await own_db.commit()
    assert name not in str(await (await people("intake")).get(f"/lookups/customers?q={name}"))


async def test_the_deadline_is_counted_from_the_office_calendar(people, office, own_db):
    person = await applicant(own_db)
    privacy = await people("privacy")
    case = await privacy.create("privacy-cases", customer_id=str(person.id), jurisdiction_id=office["id"], request_type="ACCESS")
    assert datetime.fromisoformat(case["deadline_at"]) > as_utc(utc_now()) + timedelta(days=2)
    report = await privacy.get("/reports/RPT-18", params={"date_from": "2026-01-01", "date_to": "2090-01-01"})
    assert case["id"] in str(report["rows"])

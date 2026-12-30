"""M07 Licence letters (TS-031 to TS-035)."""
import uuid
from datetime import timedelta

import pytest
import pytest_asyncio
from sqlalchemy import select, update

from app.models.auth import AuditLog
from app.models.base import utc_now
from app.models.jurisdiction import CasePolicy
from app.models.licensing import Application, Letter, LetterSnapshot, NumberSeries, SiteAddress, Submission
from app.models.operations import ServiceSite
from app.resources.intake import seal
from tests.test_foundation import second_authority
from tests.test_intake import TODAY, open_year
from tests.test_operations import sites  # noqa: F401
from tests.test_review import approved, at_once, forwarded, submitted

pytestmark = [pytest.mark.asyncio, pytest.mark.usefixtures("sites")]


async def open_series(people, year, last=0, prefix=None):
    approver = await people("approver")
    return await approver.act("number-series", await approver.create("number-series", operation_year_id=year["id"], last_value=last, prefix=prefix), "open")


@pytest_asyncio.fixture
async def ready(people, office):
    """A year whose numbers stand at 114, and a letter of it that waits for its number."""
    year = await open_year(await people("intake"), office)
    series = await open_series(people, year, 114)

    async def letter():
        case = await submitted(people, office, year)
        done = await approved(people, case)
        return await (await people("approver")).get(f"/letters/{done['outcome']['letter']}"), case

    return year, series, letter


async def test_ac061_two_reservations_at_once_give_115_and_116(people, ready, own_db):
    approver = await people("approver")
    _, series, _ = ready
    call = (approver, f"/number-series/{series['id']}/reserve", series, {"reason": "Paper form"})
    answers = await at_once(call, call)
    assert sorted(body["data"]["outcome"]["number"] for _, body in answers) == ["115", "116"]
    assert (await approver.get(f"/number-series/{series['id']}"))["last_value"] == 116
    log = str((await own_db.execute(select(AuditLog.new_values).where(AuditLog.entity_id == series["id"]))).scalars().all())
    assert "'115'" in log and "'116'" in log and "Paper form" in log
    await (await people("intake")).post(f"/number-series/{series['id']}/reserve", {"row_version": 1, "parameters": {"reason": "x"}}, 403)


async def test_one_open_series_and_no_number_of_the_old_register_again(people, office, own_db):
    approver = await people("approver")
    year = await open_year(await people("intake"), office)
    own_db.add(Letter(letter_no="KH-57", operation_year_id=uuid.UUID(year["id"]), state="IMPORTED"))
    await own_db.commit()
    row = await approver.create("number-series", operation_year_id=year["id"], prefix="KH-", last_value=50)
    error = await approver.act("number-series", row, "open", 409)
    assert error["code"] == "SERIES_BEHIND" and error["details"]["highest_used"] == 57
    await approver.patch("number-series", row, last_value=57)
    assert (await approver.act("number-series", row, "open"))["outcome"]["next_number"] == "KH-58"
    other = await approver.create("number-series", operation_year_id=year["id"])
    assert other["prefix"] == "" and (await approver.act("number-series", other, "open", 409))["code"] == "SERIES_OPEN"
    assert (await approver.patch("number-series", await approver.get(f"/number-series/{row['id']}"), 409, last_value=1))["code"] == "INVALID_STATE"


async def test_nfr42_two_authorities_use_the_same_numbers(people, ready):
    _, other = await second_authority(people)
    role = next(r for r in await other.get("/roles?page_size=100") if r["code"] == "ADMINISTRATOR")
    await other.patch("roles", role, rights={"iam": "VCUM", "jur": "VCUM", "app": "VCUM", "lic": "VCUMA"})
    theirs = await other.create("jurisdictions", country_code="KH", office_ref="B", time_zone="Asia/Phnom_Penh", official_languages=["en"], weekend_days=[5, 6], privacy_response_days=3)
    year = await other.create("operation-years", jurisdiction_id=theirs["id"], year_value=ready[0]["year_value"], opens_on=str(TODAY), closes_on=str(TODAY + timedelta(days=5)))
    row = await other.act("number-series", await other.create("number-series", operation_year_id=year["id"], last_value=114), "open")
    approver = await people("approver")
    assert (await other.act("number-series", row, "reserve", reason="x"))["outcome"]["number"] == (await approver.act("number-series", ready[1], "reserve", reason="x"))["outcome"]["number"] == "115"


async def test_ac063_two_identical_requests_make_one_letter(people, ready):
    approver, reviewer, auditor = await people("approver"), await people("reviewer"), await people("auditor")
    year, series, letter = ready
    row, case = await letter()
    assert row["state"] == "PENDING" and row["extra"]["decision"]["decided_by"] == "approver"
    assert (await approver.create("letters", 409, decision_id=row["decision_id"]))["code"] == "DUPLICATE_LETTER"
    call = (approver, f"/letters/{row['id']}/issue", row, {})
    answers = await at_once(call, call, call)
    assert [status for status, _ in answers] == [200, 200, 200], answers
    assert {body["data"]["outcome"]["letter_no"] for _, body in answers} == {"115"} and sum("issued_before" in body["data"]["outcome"] for _, body in answers) == 2
    assert (await approver.get(f"/number-series/{series['id']}"))["last_value"] == 115
    assert len(await approver.get(f"/letters?decision_id={row['decision_id']}")) == 1
    done = await approver.get(f"/letters/{row['id']}")
    today = (await approver.get("/auth/me"))["today"]
    assert done["civil_date"] == today and str(int(today[:4])) in done["date_en"] and done["date_kh"]
    assert (await approver.get(f"/applications/{case['id']}"))["state"] == "ISSUED"
    # NFR-38: from the letter to approver, revision and seal
    chain = (await auditor.get(f"/letters/{row['id']}"))["extra"]
    assert chain["decision"]["decided_by"] == "approver" and chain["decision"]["revision_no"] == 1 and chain["snapshot"]["unchanged"]
    await reviewer.post(f"/letters/{row['id']}/issue", {"row_version": 1, "parameters": {}}, 403)
    second, _ = await letter()
    assert (await approver.act("letters", second, "issue"))["letter_no"] == "116"


async def test_ac065_a_later_change_of_the_name_leaves_the_seal(people, ready, own_db):
    approver, intake = await people("approver"), await people("intake")
    row, case = await ready[2]()
    await approver.act("letters", row, "issue")
    sealed = (await approver.get(f"/letter-snapshots?letter_id={row['id']}"))[0]
    before = await approver.get(f"/letter-snapshots/{sealed['id']}")
    content = (await own_db.execute(select(LetterSnapshot).where(LetterSnapshot.id == uuid.UUID(sealed["id"])))).scalar_one().payload_json
    person = await intake.get(f"/customers/{case['customer_id']}")
    assert content["applicant"]["name_en"].startswith(person["family_en"]) and content["letter_no"] == "115" and content["date_kh"] and content["description_en"] and content["description_kh"]
    assert content["premises"]["stall_numbers"]["km"] == "០០៧"
    await intake.patch("customers", person, family_en="Married")
    after = await approver.get(f"/letter-snapshots/{sealed['id']}")
    assert after["digest"] == before["digest"] == seal(content) and after["extra"]["unchanged_since_seal"]
    assert person["family_en"] in str((await own_db.execute(select(LetterSnapshot).where(LetterSnapshot.id == uuid.UUID(sealed["id"])).execution_options(populate_existing=True))).scalar_one().payload_json)
    await approver.call("PATCH", f"/letter-snapshots/{sealed['id']}", 405, json={"digest": "x", "row_version": 1})
    # Whoever may read letters but not applicants does not see the name
    analyst = await (await people("analyst")).get(f"/letter-snapshots/{sealed['id']}")
    assert person["family_en"] not in str(analyst) and analyst["extra"]["content"]["letter_no"] == "115"


async def test_ac067_a_voided_number_is_not_used_again(people, ready):
    approver, intake = await people("approver"), await people("intake")
    year, series, letter = ready
    row, case = await letter()
    assert (await approver.create("voids", 409, letter_id=row["id"], reason="x", authorized_by="Director"))["code"] == "LETTER_NOT_ISSUED"
    await approver.act("letters", row, "issue")
    void = await approver.create("voids", letter_id=row["id"], reason="Printed for the wrong person", authorized_by="Director, order 12")
    done = await approver.act("voids", void, "confirm")
    assert done["outcome"] == {"letter_no": "115", "next_number": "116"}
    old = await approver.get(f"/letters/{row['id']}")
    assert old["state"] == "VOIDED" and old["letter_no"] == "115" and old["extra"]["void"]["reason"] == "Printed for the wrong person"
    assert (await approver.act("letters", row, "issue", 409))["code"] == "INVALID_STATE"
    assert (await approver.create("replacements", 409, letter_id=row["id"], reason="x"))["code"] == "LETTER_NOT_ISSUED"
    # The same store may ask again, and gets the next number
    again = await intake.create("applications", customer_id=case["customer_id"], store_id=case["store_id"], operation_year_id=year["id"], request_kind="NEW")
    await intake.act("applications", again, "submit")
    from tests.test_review import bind
    await bind(people, again)
    new = (await approved(people, again))["outcome"]["letter"]
    assert (await approver.act("letters", {"id": new}, "issue"))["letter_no"] == "116"


async def test_ac069_a_replacement_points_back_to_one_original(people, ready):
    approver, intake = await people("approver"), await people("intake")
    row, case = await ready[2]()
    await approver.act("letters", row, "issue")
    wrong = (await approver.get(f"/letter-snapshots?letter_id={row['id']}"))[0]
    link = await approver.create("replacements", letter_id=row["id"], reason="The surname is misspelt")
    assert (await approver.create("replacements", 409, letter_id=row["id"], reason="Twice"))["code"] == "DUPLICATE_REPLACEMENT"
    await intake.patch("customers", await intake.get(f"/customers/{case['customer_id']}"), family_en="Corrected")
    if (await intake.get(f"/customers/{case['customer_id']}"))["state"] != "CHECKED":
        assert (await approver.act("replacements", link, "link", 409))["code"] == "RECORDS_NOT_CHECKED"
        await intake.act("customers", {"id": case["customer_id"]}, "check")
    done = await approver.act("replacements", link, "link")
    assert done["outcome"]["original"] == "115" and done["outcome"]["letter_no"] == "116"
    old, new = await approver.get(f"/letters/{row['id']}"), await approver.get(f"/letters/{done['successor_ref']}")
    assert old["state"] == "SUPERSEDED" and old["letter_no"] == "115" and old["extra"]["replaced_by"]["letter_no"] == "116"
    assert new["state"] == "ISSUED" and new["extra"]["replaces"]["letter_no"] == "115" and new["decision_id"] == old["decision_id"]
    assert (await approver.get(f"/letter-snapshots/{wrong['id']}"))["digest"] == wrong["digest"]
    corrected = (await approver.get(f"/letter-snapshots?letter_id={new['id']}"))[0]
    assert "Corrected" in str((await approver.get(f"/letter-snapshots/{corrected['id']}"))["extra"]["content"]) or corrected["digest"] != wrong["digest"]
    assert (await approver.act("replacements", link, "link", 409))["code"] == "INVALID_STATE"
    # The list of holders names the person once, under the corrected number
    listed = await intake.get(f"/reports/RPT-21?date_from={new['civil_date']}&date_to={new['civil_date']}")
    assert [(r[1], r[-1]) for r in listed["rows"] if r[3].startswith("Corrected")] == [("116", "ISSUED")]


async def test_no_number_is_used_when_something_is_missing(people, office, ready, own_db):
    """Writer, series, description, place: each stops the issue and the counter stays."""
    approver = await people("approver")
    year, series, letter = ready
    row, case = await letter()

    async def counter():
        return (await approver.get(f"/number-series/{series['id']}"))["last_value"]

    await own_db.execute(update(ServiceSite).where(ServiceSite.region_code == "KH-PNH").values(writer_lease_until=utc_now() - timedelta(minutes=1)))
    await own_db.commit()
    assert (await approver.act("letters", row, "issue", 503))["code"] == "WRITER_UNAVAILABLE" and await counter() == 114
    await own_db.execute(update(ServiceSite).where(ServiceSite.region_code == "KH-PNH").values(writer_lease_until=utc_now() + timedelta(minutes=15)))
    await own_db.commit()
    text = (await approver.get(f"/letters/{row['id']}"))["description_en"]
    await approver.patch("letters", await approver.get(f"/letters/{row['id']}"), description_en=None)
    assert (await approver.act("letters", row, "issue", 422))["code"] == "DESCRIPTION_MISSING" and await counter() == 114
    await approver.patch("letters", await approver.get(f"/letters/{row['id']}"), description_en=text)
    await approver.act("number-series", series, "close")
    assert (await approver.act("letters", row, "issue", 409))["code"] == "NO_SERIES"
    await own_db.execute(update(NumberSeries).where(NumberSeries.id == uuid.UUID(series["id"])).values(state="OPEN"))
    await own_db.commit()
    assert (await approver.get(f"/letters/{row['id']}"))["letter_no"] == ""
    assert (await approver.act("letters", row, "issue"))["letter_no"] == "115"


async def test_a_moved_store_needs_a_new_review(people, ready):
    approver, intake = await people("approver"), await people("intake")
    row, case = await ready[2]()
    village = (await intake.get("/lookups/villages?q=01010101"))[0]["id"]
    move = await intake.create("site-changes", store_id=case["store_id"], effective_on=(await intake.get("/auth/me"))["today"], reason="New market", new_village_id=village, new_store_no_en="9", new_store_no_kh="៩")
    await intake.act("site-changes", move, "apply")
    assert (await approver.act("letters", row, "issue", 409))["code"] == "PREMISES_MOVED"


async def test_letters_of_the_old_database_are_verified_and_sealed(people, own_db, office):
    approver, intake = await people("approver"), await people("intake")
    case = (await intake.get("/applications?page_size=1"))[0]
    content = {"letterno": "77", "companyname": "Old", "lastnameen": "Hidden"}
    letter = Letter(letter_no="77", customer_id=uuid.UUID(case["customer_id"]), store_id=uuid.UUID(case["store_id"]), operation_year_id=uuid.UUID(case["operation_year_id"]), state="IMPORTED")
    broken = Letter(letter_no="78", state="IMPORTED")
    own_db.add_all([letter, broken])
    await own_db.flush()
    snapshot = LetterSnapshot(letter_id=letter.id, payload_json=content, digest=seal(content), state="LEGACY")
    own_db.add(snapshot)
    await own_db.commit()
    assert (await approver.act("letter-snapshots", {"id": str(snapshot.id)}, "seal", 409))["code"] == "LETTER_NOT_ISSUED"
    assert (await approver.act("letters", {"id": str(broken.id)}, "verify", 409, source_ref="p. 1"))["code"] == "LETTER_INCOMPLETE"
    assert (await approver.act("letters", {"id": str(letter.id)}, "verify", source_ref="Register 2026, page 4"))["state"] == "VERIFIED"
    done = await approver.act("letter-snapshots", {"id": str(snapshot.id)}, "seal")
    assert done["state"] == "SEALED" and done["digest"] == seal(content)
    assert "Hidden" not in str(await (await people("analyst")).get(f"/letter-snapshots/{snapshot.id}"))


async def test_every_other_reason_to_refuse_an_issue(people, ready, own_db):
    """Case, revision, policy, name, address: each has its own answer and none uses a number."""
    approver, intake = await people("approver"), await people("intake")
    _, series, letter = ready
    row, case = await letter()
    key = uuid.UUID(case["id"])

    async def broken(model, where, wrong, code):
        keep = {n: (await own_db.execute(select(getattr(model, n)).where(where))).scalar_one() for n in wrong}
        await own_db.execute(update(model).where(where).values(**wrong))
        await own_db.commit()
        assert (await approver.act("letters", row, "issue", 409))["code"] == code
        await own_db.execute(update(model).where(where).values(**keep))
        await own_db.commit()

    payload = (await own_db.execute(select(Submission.payload).where(Submission.application_id == key))).scalar_one()
    nameless = {**payload, "applicant": {**payload["applicant"], "family_en": None, "given_en": None}}
    await broken(Application, Application.id == key, {"state": "REFUSED"}, "NOT_APPROVED")
    await broken(Submission, Submission.application_id == key, {"payload": {}}, "REVISION_CHANGED")
    await broken(Submission, Submission.application_id == key, {"payload": nameless, "digest": seal(nameless)}, "NAME_MISSING")
    await broken(SiteAddress, SiteAddress.store_id == uuid.UUID(case["store_id"]), {"state": "SUPERSEDED"}, "ADDRESS_NOT_READY")
    other = (await intake.get("/applications?state=DRAFT"))[0]
    policy = await own_db.scalar(select(CasePolicy.id).where(CasePolicy.application_id == key))
    await broken(CasePolicy, CasePolicy.id == policy, {"application_id": uuid.UUID(other["id"])}, "POLICY_NOT_BOUND")
    assert (await approver.get(f"/number-series/{series['id']}"))["last_value"] == 114
    assert (await approver.act("letters", row, "issue"))["letter_no"] == "115"
    # A replacement needs a complete address too
    link = await approver.create("replacements", letter_id=row["id"], reason="Misprint")
    await own_db.execute(update(SiteAddress).where(SiteAddress.store_id == uuid.UUID(case["store_id"])).values(state="SUPERSEDED"))
    await own_db.commit()
    assert (await approver.act("replacements", link, "link", 409))["code"] == "ADDRESS_NOT_READY"
    assert (await approver.get(f"/letters/{row['id']}"))["state"] == "ISSUED"


async def test_letter_and_contents_can_be_prepared_by_hand(people, office, ready, own_db):
    approver = await people("approver")
    row, _ = await ready[2]()
    await own_db.delete(await own_db.get(Letter, uuid.UUID(row["id"])))
    await own_db.commit()
    again = await approver.create("letters", decision_id=row["decision_id"], description_en="Ground floor")
    assert again["state"] == "PENDING" and again["description_en"] == "Ground floor" and again["description_kh"]
    look = await approver.create("letter-snapshots", letter_id=again["id"])
    assert (await approver.create("letter-snapshots", 409, letter_id=again["id"]))["code"] == "DUPLICATE_SNAPSHOT"
    await approver.act("letters", again, "issue")
    sealed = await approver.get(f"/letter-snapshots/{look['id']}")
    assert sealed["state"] == "SEALED" and sealed["digest"] != look["digest"] and sealed["extra"]["content"]["letter_no"] == "115"
    waiting = await forwarded(people, await submitted(people, office))
    assert (await approver.create("letters", 409, decision_id=waiting["id"]))["code"] == "NOT_APPROVED"
    # Letters without contents, with changed contents, and with contents that retention has removed
    letters = [Letter(letter_no=f"V{n}", operation_year_id=uuid.UUID(ready[0]["id"]), customer_id=uuid.UUID(again["customer_id"]), store_id=uuid.UUID(again["store_id"]), state="VERIFIED") for n in range(3)]
    own_db.add_all(letters)
    await own_db.flush()
    changed, gone = LetterSnapshot(letter_id=letters[1].id, payload_json={"letterno": "x"}, digest="0" * 64, state="LEGACY"), LetterSnapshot(letter_id=letters[2].id, payload_json={}, digest="0" * 64, state="LEGACY", disposed=True)
    own_db.add_all([changed, gone])
    await own_db.commit()
    made = await approver.create("letter-snapshots", letter_id=str(letters[0].id))
    assert (await approver.act("letter-snapshots", made, "seal"))["state"] == "SEALED"
    assert (await approver.act("letter-snapshots", {"id": str(changed.id)}, "seal", 409))["code"] == "DIGEST_DIFFERS"
    assert (await approver.act("letter-snapshots", {"id": str(gone.id)}, "seal", 409))["code"] == "CONTENTS_REMOVED"
    assert (await approver.get(f"/letter-snapshots/{gone.id}"))["extra"]["content"] is None


async def test_prefix_and_last_number_may_be_emptied_in_a_draft(people, office):
    approver = await people("approver")
    year = await open_year(await people("intake"), office)
    row = await approver.create("number-series", operation_year_id=year["id"], prefix="A-", last_value=5)
    row = await approver.patch("number-series", row, prefix=None, last_value=None)
    assert row["prefix"] == "" and row["last_value"] == 0


async def test_nfr26_the_exact_number_comes_alone(people):
    """114 finds letter 114, not every letter with 114 in it. A part of a number still finds all of them."""
    approver = await people("approver")
    numbers = lambda rows: {r["letter_no"] for r in rows}  # noqa: E731
    assert numbers(await approver.get("/letters?q=114")) == numbers(await approver.get("/letters?letter_no=114")) == {"114"}
    assert {"110", "112", "114"} <= numbers(await approver.get("/letters?q=11&page_size=100"))

"""M08 Annual renewal (TS-036 to TS-040)."""
import uuid
from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select, update

from app.models.licensing import Eligibility, Finding, Letter, OperationYear, Renewal, Succession, YearLink
from tests.test_intake import item, open_year, upload
from tests.test_letters import open_series
from tests.test_intake import scanner  # noqa: F401
from tests.test_operations import sites  # noqa: F401
from tests.test_review import approved, bind, claimed, forwarded, full_person, full_shop, submitted

pytestmark = [pytest.mark.asyncio, pytest.mark.usefixtures("sites", "scanner")]


@pytest_asyncio.fixture
async def issued(people, office):
    """Last year's letter, and an open next year that asks for the old letter."""
    intake, approver = await people("intake"), await people("approver")
    old_year = await open_year(intake, office)
    await open_series(people, old_year, int(old_year["year_value"]) * 100)
    case = await submitted(people, office, old_year)
    letter = await approver.act("letters", {"id": (await approved(people, case))["outcome"]["letter"]}, "issue")
    new_year = await open_year(intake, office)
    position = await intake.act("requirements", await item(intake, new_year, "RENEWAL", "PRIOR_LETTER"), "publish")
    return case, letter, old_year, new_year, position


async def renewal(people, issued, store=None, customer=None, year=None, link=True):
    intake = await people("intake")
    case, letter, _, new_year, position = issued
    request = await intake.create("applications", customer_id=customer or case["customer_id"], store_id=store or case["store_id"], operation_year_id=(year or new_year)["id"], request_kind="RENEWAL")
    if year is None:
        await intake.act("evidence", await upload(intake, request, position), "accept")
    row = await intake.create("renewals", application_id=request["id"], old_letter_no=letter["letter_no"])
    return request, await intake.act("renewals", row, "link") if link else row


async def part(who, path, row):
    return (await who.get(f"/{path}?renewal_id={row['id']}"))


async def prepared(people, row):
    intake = await people("intake")
    await intake.act("eligibility", (await part(intake, "eligibility", row))[0], "check")
    await intake.act("year-links", (await part(intake, "year-links", row))[0], "validate")
    for d in await part(intake, "renewal-diffs", row):
        await intake.act("renewal-diffs", d, "acknowledge")
    return await intake.get(f"/renewals/{row['id']}")


async def test_ac071_two_letters_with_one_number_are_chosen_by_hand(people, issued, own_db):
    intake = await people("intake")
    case, letter, *_ = issued
    twin = Letter(letter_no=letter["letter_no"], customer_id=uuid.UUID(case["customer_id"]), store_id=uuid.UUID(case["store_id"]), operation_year_id=uuid.UUID(case["operation_year_id"]), state="IMPORTED")
    own_db.add(twin)
    await own_db.commit()
    request, row = await renewal(people, issued)
    assert row["letter_id"] == letter["id"] and not row["outcome"]["chosen_by_hand"]      # only one of them is verified
    twin.state = "VERIFIED"
    await own_db.commit()
    error = await intake.act("renewals", row, "link", 409)
    assert error["code"] == "PREDECESSOR_AMBIGUOUS" and {c["letter"] for c in error["details"]["candidates"]} == {letter["id"], str(twin.id)}
    chosen = await intake.act("renewals", row, "link", letter_id=str(twin.id))
    assert chosen["letter_id"] == str(twin.id) and chosen["outcome"]["chosen_by_hand"]
    # Not verified, or not there at all
    await own_db.execute(update(Letter).where(Letter.id == twin.id).values(state="IMPORTED", letter_no="IMP-1"))
    await own_db.commit()
    await intake.patch("renewals", await intake.get(f"/renewals/{row['id']}"), old_letter_no="IMP-1")
    assert (await intake.act("renewals", row, "link", 409))["code"] == "PREDECESSOR_NOT_VERIFIED"
    changed = await intake.get(f"/renewals/{row['id']}")
    assert changed["state"] == "DRAFT" and changed["letter_id"] is None and await part(intake, "eligibility", row) == []
    await intake.patch("renewals", changed, old_letter_no="nowhere")
    assert (await intake.act("renewals", row, "link", 422))["code"] == "PREDECESSOR_NOT_FOUND"
    assert (await intake.create("renewals", 409, application_id=request["id"], old_letter_no="1"))["code"] == "DUPLICATE_RENEWAL"
    assert (await intake.act("applications", request, "submit", 409))["code"] == "RENEWAL_NOT_READY"


async def test_only_an_application_for_a_renewal_has_a_predecessor(people, issued, office):
    intake = await people("intake")
    case, letter, *_ = issued
    assert (await intake.create("renewals", 422, application_id=case["id"], old_letter_no="1"))["code"] == "NOT_A_RENEWAL"


async def test_ac073_another_owner_sends_the_case_to_review(people, issued, own_db):
    intake, reviewer = await people("intake"), await people("reviewer")
    buyer = await full_person(intake)
    store = await full_shop(intake, buyer)
    request, row = await renewal(people, issued, store["id"], buyer["id"])
    result = await intake.act("eligibility", (await part(intake, "eligibility", row))[0], "check")
    assert result["result"] == "REVIEW" and result["differences"] == ["OWNER", "STORE"] and result["checked_at"]
    await prepared(people, row)
    await intake.act("applications", request, "submit")
    await bind(people, request)
    work = await claimed(people, request)
    found = {f["item_code"]: f["severity"] for f in work["extra"]["findings"]}
    assert found == {"OWNER_CHANGED": "MANDATORY", "STORE_CHANGED": "MANDATORY"}
    advice = await reviewer.create("recommendations", assignment_id=work["id"], outcome="APPROVE", rationale="Complete")
    assert (await reviewer.act("recommendations", advice, "forward", 409))["code"] == "FINDINGS_OPEN"
    # Given back and claimed again: the findings are not doubled
    await reviewer.act("assignments", work, "release", reason="Leave")
    await reviewer.act("assignments", work, "claim")
    assert await own_db.scalar(select(func.count(Finding.id)).where(Finding.assignment_id == uuid.UUID(work["id"]))) == 2
    # The same owner and store is simply eligible
    _, same = await renewal(people, issued)
    assert (await intake.act("eligibility", (await part(intake, "eligibility", same))[0], "check"))["result"] == "ELIGIBLE"


async def test_ac075_the_new_year_is_later(people, issued):
    intake = await people("intake")
    case, letter, old_year, new_year, _ = issued
    _, same = await renewal(people, issued, year=old_year)
    error = await intake.act("year-links", (await part(intake, "year-links", same))[0], "validate", 422)
    assert error["code"] == "YEAR_NOT_LATER" and error["details"][0]["field"] == "operation_year_id"
    assert (await part(intake, "year-links", same))[0]["state"] == "DRAFT"
    _, row = await renewal(people, issued)
    done = await intake.act("year-links", (await part(intake, "year-links", row))[0], "validate")
    assert done["outcome"]["target_year"] == new_year["year_value"] and done["previous_year"] == old_year["year_value"]


async def test_ac077_every_changed_field_is_shown_before_the_submission(people, issued):
    intake = await people("intake")
    case, *_ = issued
    line = await intake.create("site-addresses", store_id=case["store_id"], line_en="Stall 007,  new building", line_kh="តូប ០០៧ អគារថ្មី")
    await intake.act("site-addresses", line, "confirm")
    request, row = await renewal(people, issued)
    diffs = await part(intake, "renewal-diffs", row)
    assert {d["field_name"] for d in diffs} == {"description_en", "description_kh"} == set(row["outcome"]["changed_fields"])
    one = next(d for d in diffs if d["field_name"] == "description_en")
    assert one["prior_value"] == "Stall 007, Phnom Penh" and one["proposed_value"] == "Stall 007,  new building"
    await intake.act("eligibility", (await part(intake, "eligibility", row))[0], "check")
    await intake.act("year-links", (await part(intake, "year-links", row))[0], "validate")
    assert (await intake.act("applications", request, "submit", 409))["details"]["to_do"] == ["Acknowledge every changed field"]
    for d in diffs:
        await intake.act("renewal-diffs", d, "acknowledge")
    # A change after that has to be looked at again
    other = await intake.create("site-addresses", store_id=case["store_id"], line_en="Stall 007, third floor", line_kh="តូប ០០៧ អគារថ្មី")
    await intake.act("site-addresses", other, "confirm")
    assert (await intake.act("applications", request, "submit", 409))["code"] == "RENEWAL_NOT_READY"
    left = [d for d in await part(intake, "renewal-diffs", row) if d["state"] == "DRAFT"]
    assert [d["proposed_value"] for d in left] == ["Stall 007, third floor"]
    await intake.act("renewal-diffs", left[0], "acknowledge")
    done = await intake.act("applications", request, "submit")
    revision = await intake.get(f"/submissions/{done['outcome']['submission']}")
    assert len(revision["extra"]["content"]["renewal"]["changes"]) == 2 and (await intake.get(f"/renewals/{row['id']}"))["state"] == "SUBMITTED"
    await intake.act("applications", request, "take-back", reason="x")
    assert (await intake.get(f"/renewals/{row['id']}"))["state"] == "CHECKED"


async def test_ac079_a_refused_request_leaves_the_old_licence_as_it_was(people, issued):
    intake, approver = await people("intake"), await people("approver")
    _, letter, *_ = issued
    before = await approver.get(f"/letters/{letter['id']}")
    request, row = await renewal(people, issued)
    await prepared(people, row)
    await intake.act("applications", request, "submit")
    await bind(people, request)
    await approver.act("decisions", await forwarded(people, request, "REFUSE"), "authorize", outcome="REFUSED", reason="Not suitable")
    assert (await intake.get(f"/renewals/{row['id']}"))["state"] == "REFUSED"
    assert await approver.get(f"/letters/{letter['id']}") == before
    assert (await intake.create("successions", 409, renewal_id=row["id"]))["code"] == "INVALID_STATE"


async def test_the_old_licence_counts_until_the_new_one_starts(people, issued, own_db):
    intake, approver = await people("intake"), await people("approver")
    _, letter, _, new_year, _ = issued
    request, row = await renewal(people, issued)
    await prepared(people, row)
    await intake.act("applications", request, "submit")
    await bind(people, request)
    pending = (await approved(people, request))["outcome"]["letter"]
    assert (await intake.create("successions", 409, renewal_id=row["id"]))["code"] == "SUCCESSOR_NOT_ISSUED"
    await open_series(people, new_year, int(new_year["year_value"]) * 100)
    new = await approver.act("letters", {"id": pending}, "issue")
    change = (await part(intake, "successions", row))[0]
    assert change["letter_id"] == new["id"] and change["effective_on"] == f"{new_year['year_value']}-01-01" == new["outcome"]["effective_on"]
    assert (await intake.act("successions", change, "complete", 409))["code"] == "NOT_YET_EFFECTIVE"
    assert (await approver.get(f"/letters/{letter['id']}"))["state"] == "ISSUED"
    await own_db.execute(update(Succession).where(Succession.id == uuid.UUID(change["id"])).values(effective_on=date(2026, 1, 1)))
    await own_db.commit()
    done = await intake.act("successions", change, "complete")
    assert done["outcome"]["old_state"] == "SUPERSEDED" and (await intake.get(f"/renewals/{row['id']}"))["state"] == "COMPLETED"
    assert (await approver.get(f"/letters/{new['id']}"))["state"] == "ISSUED"
    # A renewed letter stays in the list of holders of its own month
    listed = await intake.get(f"/reports/RPT-21?date_from={letter['civil_date']}&date_to={letter['civil_date']}")
    assert (letter["letter_no"], "SUPERSEDED") in {(r[1], r[-1]) for r in listed["rows"]}
    # AC-011: the next renewal cannot start from the letter that was replaced
    assert await own_db.scalar(select(func.count(Renewal.id)).where(Renewal.letter_id == uuid.UUID(letter["id"]))) == 1
    assert await own_db.scalar(select(OperationYear.year_value).where(OperationYear.id == uuid.UUID(new_year["id"]))) == new_year["year_value"]


async def test_an_imported_letter_keeps_its_state_after_the_change(people, issued, own_db):
    intake, approver = await people("intake"), await people("approver")
    _, letter, _, new_year, _ = issued
    await own_db.execute(update(Letter).where(Letter.id == uuid.UUID(letter["id"])).values(state="VERIFIED"))
    await own_db.commit()
    request, row = await renewal(people, issued)
    await prepared(people, row)
    await intake.act("applications", request, "submit")
    await bind(people, request)
    pending = (await approved(people, request))["outcome"]["letter"]
    await open_series(people, new_year, int(new_year["year_value"]) * 100)
    await approver.act("letters", {"id": pending}, "issue")
    change = (await part(intake, "successions", row))[0]
    await own_db.execute(update(Succession).where(Succession.id == uuid.UUID(change["id"])).values(effective_on=date(2026, 1, 1)))
    await own_db.commit()
    assert (await intake.act("successions", change, "complete"))["outcome"]["old_state"] == "VERIFIED"


async def test_what_changes_between_the_check_and_the_submission(people, issued, own_db):
    intake, reviewer = await people("intake"), await people("reviewer")
    case, letter, *_ = issued
    request, row = await renewal(people, issued)
    assert (await intake.act("renewals", row, "link", 422, letter_id=(await intake.get("/letters?q=31"))[0]["id"]))["code"] == "WRONG_PREDECESSOR"
    assert (await intake.create("year-links", 409, renewal_id=row["id"]))["code"] == "DUPLICATE_YEAR_LINK"
    assert (await intake.create("renewal-diffs", 409, renewal_id=row["id"], field_name="trading_name"))["code"] == "NO_DIFFERENCE"
    line = await intake.create("site-addresses", store_id=case["store_id"], line_en="Second place", line_kh="កន្លែងទីពីរ")
    await intake.act("site-addresses", line, "confirm")
    diff = await intake.create("renewal-diffs", renewal_id=row["id"], field_name="description_en")
    line = await intake.create("site-addresses", store_id=case["store_id"], line_en="Third place", line_kh="កន្លែងទីពីរ")
    await intake.act("site-addresses", line, "confirm")
    assert (await intake.act("renewal-diffs", diff, "acknowledge", 409))["code"] == "DIFFERENCE_CHANGED"
    assert (await intake.get(f"/renewal-diffs/{diff['id']}"))["proposed_value"] == "Third place"
    # Back to the old address: nothing is left to acknowledge
    line = await intake.create("site-addresses", store_id=case["store_id"], line_en="Stall 007, Phnom Penh", line_kh="តូប ០០៧ ភ្នំពេញ")
    await intake.act("site-addresses", line, "confirm")
    await intake.act("eligibility", (await part(intake, "eligibility", row))[0], "check")
    await intake.act("applications", request, "submit", 409)      # the year is not validated
    assert await part(intake, "renewal-diffs", row) == []
    await prepared(people, row)
    await own_db.execute(update(Letter).where(Letter.id == uuid.UUID(letter["id"])).values(state="VOIDED"))
    await own_db.commit()
    assert (await intake.act("applications", request, "submit", 409))["code"] == "PREDECESSOR_NOT_VALID"
    await own_db.execute(update(Letter).where(Letter.id == uuid.UUID(letter["id"])).values(state="ISSUED"))
    await own_db.commit()
    await intake.act("applications", request, "submit")
    assert (await intake.create("renewals", 409, application_id=request["id"], old_letter_no="1"))["code"] in ("INVALID_STATE", "DUPLICATE_RENEWAL")
    # A renewal of phase 2, submitted without this record, reaches the reviewer as a mandatory finding
    for model in (Eligibility, YearLink):
        await own_db.execute(delete(model).where(model.renewal_id == uuid.UUID(row["id"])))
    await own_db.execute(delete(Renewal).where(Renewal.id == uuid.UUID(row["id"])))
    await own_db.commit()
    work = await claimed(people, request)
    assert [f["item_code"] for f in work["extra"]["findings"]] == ["PREDECESSOR_CHANGED"]
    await reviewer.act("assignments", work, "return", reason="Link the old letter")
    assert (await intake.act("applications", request, "submit", 409))["code"] == "RENEWAL_NOT_READY"


async def test_a_replaced_successor_takes_over(people, issued):
    intake, approver = await people("intake"), await people("approver")
    _, _, _, new_year, _ = issued
    request, row = await renewal(people, issued)
    await prepared(people, row)
    await intake.act("applications", request, "submit")
    await bind(people, request)
    pending = (await approved(people, request))["outcome"]["letter"]
    await open_series(people, new_year, int(new_year["year_value"]) * 100)
    await approver.act("letters", {"id": pending}, "issue")
    link = await approver.create("replacements", letter_id=pending, reason="Misprint")
    new = (await approver.act("replacements", link, "link"))["successor_ref"]
    assert (await part(intake, "successions", row))[0]["letter_id"] == new

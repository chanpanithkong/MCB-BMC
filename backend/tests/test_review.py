"""M06 Case review (TS-026 to TS-030)."""
import asyncio
import uuid

import pytest
from sqlalchemy import func, select, update

from app.core.database import engine
from app.models.auth import AuditLog, Notification
from app.models.licensing import Application, Assignment, Decision, Submission
from app.models.oversight import Event
from tests.conftest import API
from tests.test_access import new_person
from tests.test_intake import TODAY, open_year, person, shop

pytestmark = pytest.mark.asyncio


async def full_shop(intake, customer, **kw):
    """A store that is ready for a certificate."""
    store = await shop(intake, customer, **kw)
    line = await intake.create("site-addresses", store_id=store["id"], line_en=f"Stall {store['store_no_en']}, Phnom Penh", line_kh=f"តូប {store['store_no_kh']} ភ្នំពេញ")
    await intake.act("site-addresses", line, "confirm")
    return await intake.act("stores", store, "check")


async def full_person(intake):
    return await intake.act("customers", await person(intake, dob="1990-01-01"), "check")


async def bind(people, case):
    policy, intake = await people("policy"), await people("intake")
    office = next(j for j in await policy.get("/jurisdictions?page_size=100") if j["office_ref"] == "Phnom Penh licensing office")
    in_force = await policy.get("/policy-versions/resolve", params={"jurisdiction_id": office["id"], "at": f"{TODAY}T12:00:00+07:00"})
    cls = next(c for c in await policy.get(f"/licence-classes?policy_version_id={in_force['id']}&page_size=50") if c["state"] == "VALIDATED")
    return await intake.act("case-policies", await intake.create("case-policies", application_id=case["id"], licence_class_id=cls["id"]), "bind")


async def submitted(people, office, year=None):
    """An application that waits for a reviewer. The list of this year has no mandatory position."""
    intake = await people("intake")
    customer = await full_person(intake)
    store, year = await full_shop(intake, customer), year or await open_year(intake, office)
    case = await intake.create("applications", customer_id=customer["id"], store_id=store["id"], operation_year_id=year["id"], request_kind="NEW")
    case = await intake.act("applications", case, "submit")
    await bind(people, case)
    return case


async def waiting(who, case):
    revision = (await who.get(f"/submissions?application_id={case['id']}&sort=-revision_no"))[0]
    return next(a for a in await who.get(f"/assignments?submission_id={revision['id']}") if a["state"] == "DRAFT")


async def claimed(people, case):
    reviewer = await people("reviewer")
    return await reviewer.act("assignments", await waiting(reviewer, case), "claim")


async def forwarded(people, case, outcome="APPROVE"):
    """The open decision that the approver finds."""
    reviewer, approver = await people("reviewer"), await people("approver")
    work = await claimed(people, case)
    row = await reviewer.create("recommendations", assignment_id=work["id"], outcome=outcome, rationale="Everything is there")
    done = await reviewer.act("recommendations", row, "forward")
    return await approver.get(f"/decisions/{done['outcome']['decision']}")


async def approved(people, case):
    return await (await people("approver")).act("decisions", await forwarded(people, case), "authorize", outcome="APPROVED")


async def at_once(*calls):
    """The answers of requests that arrive together, as (status, body). SQLite has no row locks, so there they come one after the other."""
    async def one(who, path, row, parameters):
        r = await who.client.post(f"{API}{path}", headers={"Authorization": f"Bearer {who.token}"}, json={"row_version": row["row_version"], "parameters": parameters})
        return r.status_code, r.json()
    if engine.dialect.name == "sqlite":
        return [await one(*c) for c in calls]
    return await asyncio.gather(*(one(*c) for c in calls))


async def test_ac051_two_claims_at_once_have_one_winner(people, office, own_db):
    reviewer = await people("reviewer")
    _, second = await new_person(people, "REVIEWER")
    for _ in range(3):
        row = await waiting(reviewer, await submitted(people, office))
        answers = await at_once((reviewer, f"/assignments/{row['id']}/claim", row, {}), (second, f"/assignments/{row['id']}/claim", row, {}))
        assert sorted(status for status, _ in answers) == [200, 409], answers
        winner = next(body["data"] for status, body in answers if status == 200)
        kept = (await own_db.execute(select(Assignment).where(Assignment.id == uuid.UUID(row["id"])).execution_options(populate_existing=True))).scalar_one()
        assert kept.state == "CLAIMED" and str(kept.user_id) == winner["user_id"]
    # The other one can neither work on it nor put the same revision on the list again
    loser = second if winner["user_id"] == (await reviewer.get("/auth/me"))["id"] else reviewer
    assert (await loser.create("findings", 403, assignment_id=row["id"], item_code="IDENTITY", severity="MINOR", note="x"))["code"] == "NOT_YOUR_CASE"
    assert (await loser.create("assignments", 409, submission_id=row["submission_id"], due_on=str(TODAY)))["code"] == "DUPLICATE_ASSIGNMENT"
    # Given back, somebody else may take it
    await loser.act("assignments", row, "release", reason="On leave")
    assert (await loser.act("assignments", row, "claim"))["extra"]["is_mine"]


async def test_ac053_ac055_an_open_defect_blocks_and_a_blank_answer_does_not_close_it(people, office):
    reviewer, intake = await people("reviewer"), await people("intake")
    case = await submitted(people, office)
    work = await claimed(people, case)
    finding = await reviewer.create("findings", assignment_id=work["id"], item_code="STALL_NUMBER", severity="MANDATORY", note="The stall number differs from the lease")
    advice = await reviewer.create("recommendations", assignment_id=work["id"], outcome="APPROVE", rationale="Complete")
    assert (await reviewer.act("recommendations", advice, "forward", 409))["details"]["findings"] == [{"item_code": "STALL_NUMBER", "state": "DRAFT"}]
    await reviewer.act("findings", finding, "raise")
    error = await reviewer.act("recommendations", advice, "forward", 409)
    assert error["code"] == "FINDINGS_OPEN" and error["details"]["findings"][0]["state"] == "RAISED"
    assert (await intake.get(f"/applications/{case['id']}"))["extra"]["findings"][0]["item_code"] == "STALL_NUMBER"
    answer = await reviewer.create("corrections", finding_id=finding["id"])
    await reviewer.patch("corrections", answer, 422, response="   ")
    assert (await reviewer.act("corrections", answer, "close", 422))["code"] == "RESPONSE_MISSING"
    assert (await reviewer.get(f"/findings/{finding['id']}"))["state"] == "RAISED"
    await reviewer.patch("corrections", await reviewer.get(f"/corrections/{answer['id']}"), response="The lease was corrected")
    closed = await reviewer.act("corrections", answer, "close")
    assert closed["resolved_at"] and (await reviewer.get(f"/findings/{finding['id']}"))["state"] == "CLOSED"
    done = await reviewer.act("recommendations", advice, "forward")
    assert done["state"] == "FORWARDED" and (await reviewer.get(f"/applications/{case['id']}"))["state"] == "REVIEWED"


async def test_ac057_a_recommendation_for_revision_1_cannot_clear_revision_2(people, office):
    reviewer, intake = await people("reviewer"), await people("intake")
    case = await submitted(people, office)
    work = await claimed(people, case)
    assert (await reviewer.act("assignments", work, "return", 409, reason="x"))["code"] == "NO_FINDING"
    finding = await reviewer.create("findings", assignment_id=work["id"], item_code="PREMISES", severity="MANDATORY", note="Photo is missing")
    await reviewer.act("findings", finding, "raise")
    old = await reviewer.create("recommendations", assignment_id=work["id"], outcome="APPROVE", rationale="Complete")
    await reviewer.act("assignments", work, "return", reason="Bring the photo")
    back = await intake.get(f"/applications/{case['id']}")
    assert back["state"] == "RETURNED" and back["return_reason"] == "Bring the photo"
    await intake.act("applications", case, "submit")
    assert (await reviewer.act("recommendations", old, "forward", 409))["code"] == "NOT_CLAIMED"
    assert (await reviewer.act("assignments", work, "claim", 409))["code"] == "INVALID_STATE"
    # The new revision has its own assignment, and the old defect still counts
    again = await claimed(people, case)
    assert again["id"] != work["id"] and again["extra"]["revision_no"] == 2 and again["extra"]["findings"][0]["state"] == "RAISED"
    new = await reviewer.create("recommendations", assignment_id=again["id"], outcome="APPROVE", rationale="Complete")
    assert (await reviewer.act("recommendations", new, "forward", 409))["code"] == "FINDINGS_OPEN"
    answer = await reviewer.create("corrections", finding_id=finding["id"], response="The photo is there")
    await reviewer.act("corrections", answer, "close")
    done = await reviewer.act("recommendations", new, "forward")
    assert done["outcome"]["revision_no"] == 2 and done["revision_digest"] == done["outcome"]["digest"]


async def test_taking_back_ends_the_review(people, office):
    reviewer, intake = await people("reviewer"), await people("intake")
    case = await submitted(people, office)
    work = await claimed(people, case)
    advice = await reviewer.create("recommendations", assignment_id=work["id"], outcome="APPROVE", rationale="Complete")
    await intake.act("applications", case, "take-back", reason="Wrong year")
    assert (await reviewer.get(f"/assignments/{work['id']}"))["state"] == "RETURNED"
    assert (await reviewer.act("recommendations", advice, "forward", 409))["code"] == "NOT_CLAIMED"


async def test_ac059_an_independent_approver_and_a_reason_for_a_refusal(people, office, own_db):
    approver = await people("approver")
    decision = await forwarded(people, await submitted(people, office))
    for name in ("intake", "reviewer"):
        await (await people(name)).post(f"/decisions/{decision['id']}/authorize", {"row_version": decision["row_version"], "parameters": {"outcome": "APPROVED"}}, 403)
    await approver.act("decisions", decision, "authorize", 422, outcome="REFUSED", reason="  ")
    error = await approver.act("decisions", decision, "authorize", 422, outcome="REFUSED")
    assert error["code"] == "REASON_REQUIRED" and error["details"][0]["field"] == "reason"
    refused = await approver.act("decisions", decision, "authorize", outcome="REFUSED", reason="The premises are not suitable")
    assert refused["state"] == "REFUSED" and refused["decided_at"] and refused["user_id"] == (await approver.get("/auth/me"))["id"]
    assert (await approver.act("decisions", decision, "authorize", 409, outcome="APPROVED"))["code"] == "INVALID_STATE"
    await approver.call("PATCH", f"/decisions/{decision['id']}", 405, json={"reason": "x", "row_version": 1})
    assert await own_db.scalar(select(func.count(Event.id)).where(Event.object_ref == f"decisions:{decision['id']}")) == 1
    # SEC-30: the officer who submitted has become an approver in the meantime
    case = await submitted(people, office)
    open_one = await forwarded(people, case)
    row, officer = await new_person(people, "APPROVER")
    await own_db.execute(update(Submission).where(Submission.application_id == uuid.UUID(case["id"])).values(submitted_by=row["username"]))
    await own_db.commit()
    error = await officer.act("decisions", open_one, "authorize", 403, outcome="APPROVED")
    assert error["code"] == "SELF_APPROVAL" and (await approver.get(f"/decisions/{open_one['id']}"))["state"] == "DRAFT"
    # Against the recommendation only with a reason
    against = await forwarded(people, await submitted(people, office), "REFUSE")
    assert (await approver.act("decisions", against, "authorize", 422, outcome="APPROVED"))["code"] == "REASON_REQUIRED"
    assert (await approver.act("decisions", against, "authorize", outcome="APPROVED", reason="The new lease was shown"))["outcome"]["against_recommendation"]


async def test_a_changed_revision_and_a_missing_policy_stop_the_case(people, office, own_db):
    reviewer, approver, intake = await people("reviewer"), await people("approver"), await people("intake")
    decision = await forwarded(people, await submitted(people, office))
    row = (await own_db.execute(select(Submission).where(Submission.digest == decision["extra"]["examined_digest"]))).scalar_one()
    row.payload = {**row.payload, "premises": {}}
    await own_db.commit()
    assert (await approver.act("decisions", decision, "authorize", 409, outcome="APPROVED"))["code"] == "REVISION_CHANGED"
    customer = await full_person(intake)
    store, year = await full_shop(intake, customer), await open_year(intake, office)
    case = await intake.act("applications", await intake.create("applications", customer_id=customer["id"], store_id=store["id"], operation_year_id=year["id"], request_kind="NEW"), "submit")
    work = await claimed(people, case)
    advice = await reviewer.create("recommendations", assignment_id=work["id"], outcome="APPROVE", rationale="Complete")
    assert (await reviewer.act("recommendations", advice, "forward", 409))["code"] == "POLICY_NOT_BOUND"


async def test_cases_of_an_earlier_version_reach_the_list(people, office, own_db):
    """After the update from phase 2, submitted applications have no assignment yet."""
    from app.resources.review import queue_waiting

    await queue_waiting(own_db)      # those of the other tests
    await own_db.commit()
    case = await submitted(people, office)
    row = await waiting(await people("reviewer"), case)
    await own_db.delete((await own_db.execute(select(Assignment).where(Assignment.id == uuid.UUID(row["id"])))).scalar_one())
    await own_db.commit()
    assert await queue_waiting(own_db) == 1 and await queue_waiting(own_db) == 0
    await own_db.commit()
    assert (await claimed(people, case))["state"] == "CLAIMED"


async def test_the_log_and_the_alerts_name_nobody(people, office, own_db):
    case = await submitted(people, office)
    decision = await approved(people, case)
    family = (await (await people("intake")).get(f"/customers/{case['customer_id']}"))["family_en"]
    for table, column in ((AuditLog, AuditLog.new_values), (Notification, Notification.message), (Event, Event.details)):
        assert not [v for v in (await own_db.execute(select(column))).scalars() if family in str(v)], table
    assert await own_db.scalar(select(Application.state).where(Application.id == uuid.UUID(case["id"]))) == "APPROVED"
    assert await own_db.scalar(select(Decision.outcome).where(Decision.id == uuid.UUID(decision["id"]))) == "APPROVED"


async def test_drafts_and_wrong_order(people, office):
    reviewer = await people("reviewer")
    case = await submitted(people, office)
    work = await claimed(people, case)
    finding = await reviewer.create("findings", assignment_id=work["id"], item_code="IDENTITY", severity="MANDATORY", note="Unreadable")
    finding = await reviewer.patch("findings", finding, note="Not readable")
    assert (await reviewer.create("corrections", 409, finding_id=finding["id"]))["code"] == "INVALID_STATE"
    advice = await reviewer.create("recommendations", assignment_id=work["id"], outcome="APPROVE", rationale="x")
    assert (await reviewer.create("decisions", 409, recommendation_id=advice["id"]))["code"] == "INVALID_STATE"
    await reviewer.act("findings", finding, "withdraw")
    assert (await reviewer.act("recommendations", advice, "forward"))["state"] == "FORWARDED"
    assert (await reviewer.create("decisions", 409, recommendation_id=advice["id"]))["code"] == "DUPLICATE_DECISION"

"""M06 Case review: one reviewer per revision, findings and corrections, a recommendation bound to the revision, and the
decision of an independent approver (FR-051 to FR-060)."""
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.notifications import notify
from app.core.exceptions import AppException, conflict, unprocessable
from app.models.auth import User
from app.models.base import as_utc, utc_now
from app.models.jurisdiction import CasePolicy, Jurisdiction
from app.models.licensing import Application, Assignment, Correction, Decision, Finding, Letter, OperationYear, Recommendation, Submission
from app.resources import intake
from app.resources.applicants import short
from app.resources.intake import of_application, seal
from app.resources.jurisdiction import recheck_case
from app.services.common import get_system_settings
from app.services.engine import Action, Ctx, F, Resource, plain, register
from app.services.policy import business_deadline

REVIEW_DAYS = 10             # business days until a review is due; the date can be changed while nobody has claimed it
OPEN_FINDING = ["DRAFT", "RAISED"]
APPROVE, REFUSE = "APPROVE", "REFUSE"


def _of_submission(column):
    return lambda villages: column.in_(select(Submission.id).where(of_application(Submission.application_id)(villages)))


def _of_assignment(column):
    return lambda villages: column.in_(select(Assignment.id).where(_of_submission(Assignment.submission_id)(villages)))


def _denied(code: str, message: str, message_km: str) -> AppException:
    return AppException(403, code, message, message_km)


async def _case(ctx: Ctx, assignment: Assignment, lock: bool = False) -> tuple[Submission, Application]:
    revision = await ctx.get(Submission, assignment.submission_id, "submission_id")
    stmt = select(Application).where(Application.id == revision.application_id).execution_options(populate_existing=True)
    return revision, (await ctx.db.execute(stmt.with_for_update() if lock else stmt)).scalar_one()


async def _present(ctx: Ctx, assignment: Assignment, states: tuple[str, ...] = ("SUBMITTED",)) -> tuple[Submission, Application]:
    """The examined revision must still be the last one of its case (AC-057)."""
    revision, case = await _case(ctx, assignment, lock=True)
    last = await ctx.db.scalar(select(func.max(Submission.revision_no)).where(Submission.application_id == case.id, Submission.state == "FROZEN"))
    if revision.revision_no != last or case.state not in states or revision.state != "FROZEN":
        raise conflict("REVISION_OUTDATED", f"Revision {revision.revision_no} is not the one that waits for this step.", f"កំណែទី {revision.revision_no} មិនមែនជាកំណែដែលរង់ចាំជំហាននេះទេ។",
                       {"revision_no": revision.revision_no, "last_revision": last, "state": case.state})
    return revision, case


def _mine(ctx: Ctx, assignment: Assignment) -> None:
    if assignment.state != "CLAIMED":
        raise conflict("NOT_CLAIMED", "Claim this case first.", "សូមទទួលករណីនេះជាមុនសិន។", {"state": assignment.state})
    if assignment.user_id != ctx.me.id:
        raise _denied("NOT_YOUR_CASE", "Another reviewer works on this case", "មន្ត្រីពិនិត្យផ្សេងកំពុងធ្វើការលើករណីនេះ")


async def _locked(ctx: Ctx, assignment_id) -> Assignment:
    return (await ctx.db.execute(select(Assignment).where(Assignment.id == assignment_id).with_for_update().execution_options(populate_existing=True))).scalar_one()


def _assignments_of(application_id):
    return select(Assignment.id).join(Submission, Submission.id == Assignment.submission_id).where(Submission.application_id == application_id)


async def _findings(ctx: Ctx, application_id, *conditions) -> list[Finding]:
    """Of every revision of the case: a defect of revision 1 does not vanish with revision 2."""
    return list((await ctx.db.execute(select(Finding).where(Finding.assignment_id.in_(_assignments_of(application_id)), *conditions).order_by(Finding.created_at))).scalars())


# ─── Joining in with intake ────────────────────────────────────────────────
async def _put_on_list(db: AsyncSession, case: Application, revision: Submission, zone: ZoneInfo) -> None:
    year = (await db.execute(select(OperationYear).where(OperationYear.id == case.operation_year_id))).scalar_one()
    office = await db.get(Jurisdiction, year.jurisdiction_id) if year.jurisdiction_id else None
    due = business_deadline(utc_now(), REVIEW_DAYS, zone, office.weekend_days or [] if office else [5, 6], office.holidays or [] if office else [])
    db.add(Assignment(submission_id=revision.id, due_on=due.astimezone(zone).date()))
    await db.flush()


async def _queue(ctx: Ctx, case: Application, revision: Submission) -> None:
    await _put_on_list(ctx.db, case, revision, ctx.me.zone)


async def queue_waiting(db: AsyncSession) -> int:
    """Housekeeping: applications that were submitted before this program had a review list. Returns how many it added."""
    known = select(Assignment.id).where(Assignment.submission_id == Submission.id).exists()
    newest = select(func.max(Submission.revision_no)).where(Submission.application_id == Application.id, Submission.state == "FROZEN").correlate(Application).scalar_subquery()
    rows = (await db.execute(select(Application, Submission).join(Submission, Submission.application_id == Application.id)
                             .where(Application.state == "SUBMITTED", Submission.state == "FROZEN", Submission.revision_no == newest, ~known).order_by(Application.submitted_at).limit(200))).all()
    zone = ZoneInfo((await get_system_settings(db)).timezone or "Asia/Phnom_Penh") if rows else None
    for case, revision in rows:
        await _put_on_list(db, case, revision, zone)
    return len(rows)


async def _withdraw(ctx: Ctx, case: Application) -> None:
    await ctx.db.execute(update(Assignment).where(Assignment.id.in_(_assignments_of(case.id)), Assignment.state.in_(["DRAFT", "CLAIMED"])).values(state="RETURNED").execution_options(synchronize_session=False))


async def _about_case(ctx: Ctx, case: Application) -> dict[str, Any]:
    """Intake corrects what the reviewer found, so the findings are shown with the application."""
    rows = await _findings(ctx, case.id, Finding.state != "DRAFT", Finding.state != "WITHDRAWN")
    return {"findings": [{"item_code": f.item_code, "severity": f.severity, "note": f.note, "state": f.state} for f in rows]} if rows else {}


intake.AFTER_SUBMIT.append(_queue)
intake.AFTER_TAKE_BACK.append(_withdraw)
intake.MORE_ABOUT_CASE.append(_about_case)
AFTER_CLAIM: list = []        # M08 raises a finding when owner or store changed
AFTER_DECISION: list = []     # M07 prepares the letter, M08 closes a refused renewal


# ─── Assignments ───────────────────────────────────────────────────────────
async def _assignment_create(ctx: Ctx, data: dict) -> None:
    revision = await ctx.get(Submission, data["submission_id"], "submission_id")
    await _present(ctx, Assignment(submission_id=revision.id))
    if await ctx.db.scalar(select(func.count(Assignment.id)).where(Assignment.submission_id == revision.id, Assignment.state.in_(["DRAFT", "CLAIMED", "COMPLETED"]))):
        raise conflict("DUPLICATE_ASSIGNMENT", "This revision is in the review list already.", "កំណែនេះមាននៅក្នុងបញ្ជីពិនិត្យរួចហើយ។")


async def _claim(ctx: Ctx, row: Assignment, p: dict) -> dict:
    """BR-REV-01. The case row is locked, so of two people who claim at the same moment the second one is refused."""
    revision, case = await _present(ctx, row)
    if await ctx.db.scalar(select(func.count(Assignment.id)).where(Assignment.submission_id == revision.id, Assignment.id != row.id, Assignment.state.in_(["CLAIMED", "COMPLETED"]))):
        raise conflict("ALREADY_CLAIMED", "Another reviewer has claimed this revision.", "មន្ត្រីពិនិត្យផ្សេងបានទទួលកំណែនេះហើយ។")
    row.state, row.user_id = "CLAIMED", ctx.me.id
    await ctx.db.flush()
    for step in AFTER_CLAIM:
        await step(ctx, row, case)
    return {"revision_no": revision.revision_no, "due_on": str(row.due_on)}


async def _release(ctx: Ctx, row: Assignment, p: dict) -> dict:
    """Back into the queue, also by a colleague when the reviewer is away."""
    row.state, row.user_id = "DRAFT", None
    return {"reason": p["reason"]}


async def _return(ctx: Ctx, row: Assignment, p: dict) -> dict:
    """submitted -> returned: intake corrects and submits the next revision."""
    _mine(ctx, row)
    revision, case = await _present(ctx, row)
    if not await _findings(ctx, case.id, Finding.state == "RAISED"):
        raise conflict("NO_FINDING", "Raise at least one finding first, so that intake knows what to correct.", "សូមបង្ហាញចំណុចខ្វះខាតយ៉ាងហោចណាស់មួយជាមុនសិន។")
    row.state, row.return_reason = "RETURNED", p["reason"]
    case.state, case.return_reason = "RETURNED", p["reason"]
    for step in intake.AFTER_TAKE_BACK:
        await step(ctx, case)
    await notify(ctx.db, title="Application returned for correction", message=f"{short(case.id)} · {revision.revision_no}", href=f"/applications?id={case.id}", role_code="INTAKE_CLERK", category="intake")
    return {"revision_no": revision.revision_no}


async def _assignment_extra(ctx: Ctx, row: Assignment) -> dict:
    revision, case = await _case(ctx, row)
    recommendation = (await ctx.db.execute(select(Recommendation).where(Recommendation.assignment_id == row.id))).scalar_one_or_none()
    return {"application": str(case.id), "submission": str(revision.id), "revision_no": revision.revision_no, "application_state": case.state, "submitted_by": revision.submitted_by, "submitted_at": plain(revision.decided_at),
            "is_mine": row.user_id == ctx.me.id,
            "policy_bound": await _bound_policy(ctx, case) is not None,
            "findings": [{"item_code": f.item_code, "severity": f.severity, "note": f.note, "state": f.state} for f in await _findings(ctx, case.id)],
            **({"recommendation": {"outcome": recommendation.outcome, "state": recommendation.state}} if recommendation else {})}


register(Resource(
    path="assignments", module="rev", model=Assignment, title="Assignments", ui="UI-REV-01", api=1, purpose="Allow only one active reviewer for a revision.",
    label=lambda r: f"{short(r.id)} · {r.due_on}", search=["return_reason"], states=["DRAFT", "CLAIMED", "COMPLETED", "RETURNED"], order="due_on", duplicate="ALREADY_CLAIMED", place=_of_submission(Assignment.submission_id),
    find=lambda like: Assignment.submission_id.in_(select(Submission.id).where(or_(Submission.submitted_by.ilike(like, escape="\\"), Submission.digest.ilike(like, escape="\\")))),
    fields=[F("submission_id", "Revision to review", ref="submissions", edit=False), F("user_id", "Reviewer", ref="users", required=False, write=False), F("due_on", "Due on", "day"),
            F("return_reason", "Reason of the return", "long", required=False, write=False, listed=False)],
    before_create=_assignment_create, extra=_assignment_extra,
    actions=[Action("claim", "Claim", _claim, states=["DRAFT"], api="API-REV-005", help="You become the only reviewer of this revision."),
             Action("return", "Return to intake", _return, states=["CLAIMED"], params=[F("reason", "What has to be corrected", "long")], help="For defects that need a new revision. Your findings stay open."),
             Action("release", "Give back to the list", _release, states=["CLAIMED"], params=[F("reason", "Reason", "long")], help="Another reviewer can claim it then.")]))


# ─── Findings ──────────────────────────────────────────────────────────────
ASSIGNMENT = F("assignment_id", "Assignment", ref="assignments", edit=False)


async def _finding_create(ctx: Ctx, data: dict) -> None:
    _mine(ctx, await _locked(ctx, data["assignment_id"]))


async def _finding_update(ctx: Ctx, row: Finding, data: dict) -> None:
    _mine(ctx, await _locked(ctx, row.assignment_id))


async def _raise(ctx: Ctx, row: Finding, p: dict) -> dict:
    assignment = await _locked(ctx, row.assignment_id)
    _mine(ctx, assignment)
    await _present(ctx, assignment)
    row.state = "RAISED"
    return {"blocks_recommendation": row.severity == "MANDATORY"}


async def _withdraw_finding(ctx: Ctx, row: Finding, p: dict) -> dict:
    _mine(ctx, await _locked(ctx, row.assignment_id))
    row.state = "WITHDRAWN"
    return {}


async def _finding_extra(ctx: Ctx, row: Finding) -> dict:
    rows = (await ctx.db.execute(select(Correction).where(Correction.finding_id == row.id).order_by(Correction.created_at))).scalars()
    return {"corrections": [{"response": c.response, "resolved_at": plain(c.resolved_at), "state": c.state} for c in rows]}


register(Resource(
    path="findings", module="rev", model=Finding, title="Findings", ui="UI-REV-02", api=6, purpose="Block recommendation while any mandatory defect is open.",
    label=lambda r: f"{r.item_code} · {short(r.id)}", search=["item_code", "note"], states=["DRAFT", "RAISED", "CLOSED", "WITHDRAWN"], place=_of_assignment(Finding.assignment_id),
    fields=[ASSIGNMENT, F("item_code", "Item", pattern=r"^[A-Z][A-Z0-9_]{1,39}$", max=40, help="Capital letters, such as STALL_NUMBER or IDENTITY"), F("severity", "Severity", options=["MANDATORY", "MINOR"], max=20, help="An open MANDATORY finding blocks the approval"), F("note", "Note", "long")],
    before_create=_finding_create, before_update=_finding_update, extra=_finding_extra,
    actions=[Action("raise", "Raise", _raise, states=["DRAFT"], api="API-REV-010", help="From now on intake sees this finding. It stays open until a correction is confirmed."),
             Action("withdraw", "Withdraw", _withdraw_finding, states=["DRAFT"], help="Only for a draft that nobody else has seen.")]))


# ─── Corrections ───────────────────────────────────────────────────────────
async def _reviewer_of(ctx: Ctx, finding: Finding) -> Assignment:
    """Whoever reviews the present revision closes the defects of the earlier ones too."""
    of_case = select(Submission.application_id).join(Assignment, Assignment.submission_id == Submission.id).where(Assignment.id == finding.assignment_id).scalar_subquery()
    active = (await ctx.db.execute(select(Assignment).where(Assignment.id.in_(_assignments_of(of_case)), Assignment.state == "CLAIMED").with_for_update().execution_options(populate_existing=True))).scalar_one_or_none()
    _mine(ctx, active or Assignment(state="DRAFT"))
    return active


async def _correction_create(ctx: Ctx, data: dict) -> None:
    finding = await ctx.get(Finding, data["finding_id"], "finding_id")
    if finding.state != "RAISED":
        raise conflict("INVALID_STATE", "Only a raised finding can be corrected.", "មានតែចំណុចខ្វះខាតដែលបានបង្ហាញប៉ុណ្ណោះដែលអាចកែតម្រូវបាន។", {"state": finding.state})
    await _reviewer_of(ctx, finding)


async def _correction_update(ctx: Ctx, row: Correction, data: dict) -> None:
    await _reviewer_of(ctx, await ctx.get(Finding, row.finding_id, "finding_id"))


async def _close(ctx: Ctx, row: Correction, p: dict) -> dict:
    """BR-REV-03: a response and the confirmation of the reviewer, for each defect."""
    finding = (await ctx.db.execute(select(Finding).where(Finding.id == row.finding_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    await _reviewer_of(ctx, finding)
    if not (row.response or "").strip():
        text, km = "Write down how the defect was corrected", "សូមសរសេរអំពីរបៀបដែលបានកែតម្រូវ"
        raise unprocessable("RESPONSE_MISSING", text, km, [{"field": "response", "message_en": text, "message_km": km}])
    row.state, row.resolved_at, finding.state = "CLOSED", utc_now(), "CLOSED"
    return {"finding": finding.item_code}


register(Resource(
    path="corrections", module="rev", model=Correction, title="Corrections", ui="UI-REV-03", api=11, purpose="Require a response and a reviewer confirmation for each defect.",
    label=lambda r: short(r.id), search=["response"], states=["DRAFT", "CLOSED"], duplicate="DUPLICATE_CORRECTION", place=lambda villages: Correction.finding_id.in_(select(Finding.id).where(_of_assignment(Finding.assignment_id)(villages))),
    fields=[F("finding_id", "Finding", ref="findings", edit=False), F("response", "Response", "long", required=False, help="What the applicant or intake answered or corrected"), F("resolved_at", "Resolved", "time", required=False, write=False)],
    before_create=_correction_create, before_update=_correction_update,
    actions=[Action("close", "Confirm the correction", _close, states=["DRAFT"], api="API-REV-015", help="Closes the finding. Needs a response.")]))


# ─── Recommendations ───────────────────────────────────────────────────────
async def _bound_policy(ctx: Ctx, case: Application) -> Optional[CasePolicy]:
    return (await ctx.db.execute(select(CasePolicy).where(CasePolicy.application_id == case.id, CasePolicy.submitted_policy_ref.is_not(None)))).scalar_one_or_none()


def _needs_policy() -> AppException:
    return conflict("POLICY_NOT_BOUND", "Intake has to bind the licence class of this case first (Case policies).", "មន្ត្រីទទួលពាក្យត្រូវភ្ជាប់ថ្នាក់អាជ្ញាបណ្ណនៃករណីនេះជាមុនសិន។")


async def _forward(ctx: Ctx, row: Recommendation, p: dict) -> dict:
    """BR-REV-02 and FR-057."""
    assignment = await _locked(ctx, row.assignment_id)
    _mine(ctx, assignment)
    revision, case = await _present(ctx, assignment)
    if seal(revision.payload) != revision.digest:
        raise conflict("REVISION_CHANGED", "The frozen revision does not match its digest any more. Tell operations.", "កំណែដែលបានបង្កកមិនត្រូវគ្នានឹងតម្លៃផ្ទៀងផ្ទាត់ទេ។ សូមជូនដំណឹងដល់ផ្នែកប្រតិបត្តិការ។")
    if row.outcome == APPROVE:
        still_open = await _findings(ctx, case.id, Finding.severity == "MANDATORY", Finding.state.in_(OPEN_FINDING))
        if still_open:
            raise conflict("FINDINGS_OPEN", "These mandatory findings are open: " + ", ".join(f.item_code for f in still_open) + ".", "ចំណុចខ្វះខាតចាំបាច់ទាំងនេះនៅមិនទាន់ដោះស្រាយ៖ " + ", ".join(f.item_code for f in still_open) + "។",
                           {"findings": [{"item_code": f.item_code, "state": f.state} for f in still_open]})
        if await _bound_policy(ctx, case) is None:
            raise _needs_policy()
    row.state, row.revision_digest, assignment.state, case.state = "FORWARDED", revision.digest, "COMPLETED", "REVIEWED"
    decision = Decision(recommendation_id=row.id)
    ctx.db.add(decision)
    await ctx.db.flush()
    await notify(ctx.db, title="Case ready for a decision", message=f"{short(case.id)} · {revision.revision_no}", href=f"/decisions?id={decision.id}", role_code="APPROVER", category="intake")
    return {"revision_no": revision.revision_no, "digest": revision.digest, "decision": str(decision.id)}


async def _examined(ctx: Ctx, row: Recommendation) -> dict:
    assignment = await ctx.get(Assignment, row.assignment_id, "assignment_id")
    revision, case = await _case(ctx, assignment)
    reviewer = await ctx.db.get(User, assignment.user_id) if assignment.user_id else None
    return {"application": str(case.id), "submission": str(revision.id), "revision_no": revision.revision_no, "submitted_by": revision.submitted_by, "reviewer": reviewer.username if reviewer else None, "examined_digest": row.revision_digest}


register(Resource(
    path="recommendations", module="rev", model=Recommendation, title="Recommendations", ui="UI-REV-04", api=16, purpose="Bind the recommendation to the exact examined revision.",
    label=lambda r: f"{r.outcome} · {short(r.id)}", search=["rationale"], states=["DRAFT", "FORWARDED"], duplicate="DUPLICATE_RECOMMENDATION", place=_of_assignment(Recommendation.assignment_id),
    fields=[ASSIGNMENT, F("outcome", "Recommendation", options=[APPROVE, REFUSE], max=20), F("rationale", "Rationale", "long"), F("revision_digest", "Digest (SHA-256)", required=False, write=False, listed=False)],
    before_create=_finding_create, before_update=_finding_update, extra=_examined,
    actions=[Action("forward", "Forward to the approver", _forward, states=["DRAFT"], api="API-REV-020", help="Ends your review of this revision and hands it to the approver.")]))


# ─── Decisions ─────────────────────────────────────────────────────────────
async def _decision_create(ctx: Ctx, data: dict) -> None:
    recommendation = await ctx.get(Recommendation, data["recommendation_id"], "recommendation_id")
    if recommendation.state != "FORWARDED":
        raise conflict("INVALID_STATE", "Forward the recommendation first.", "សូមបញ្ជូនអនុសាសន៍ជាមុនសិន។", {"state": recommendation.state})


async def _people_of_case(ctx: Ctx, case: Application) -> tuple[set, set]:
    """Everybody who submitted or reviewed any revision of this case (SEC-30)."""
    ids, names = {case.created_by}, set()
    for s in (await ctx.db.execute(select(Submission).where(Submission.application_id == case.id))).scalars():
        ids |= {s.created_by, s.decided_by}
        names.add(s.submitted_by)
    ids |= set((await ctx.db.execute(select(Assignment.user_id).where(Assignment.id.in_(_assignments_of(case.id))))).scalars())
    for r in (await ctx.db.execute(select(Recommendation).where(Recommendation.assignment_id.in_(_assignments_of(case.id))))).scalars():
        ids |= {r.created_by, r.decided_by}
    return ids, names


async def _authorize(ctx: Ctx, row: Decision, p: dict) -> dict:
    recommendation = await ctx.get(Recommendation, row.recommendation_id, "recommendation_id")
    assignment = await ctx.get(Assignment, recommendation.assignment_id, "assignment_id")
    ids, names = await _people_of_case(ctx, (await _case(ctx, assignment))[1])
    if ctx.me.id in ids or ctx.me.username in names:
        raise _denied("SELF_APPROVAL", "Whoever submitted or reviewed a case cannot decide it", "អ្នកដែលបានដាក់ ឬពិនិត្យករណីមិនអាចសម្រេចលើករណីនោះបានទេ")
    outcome, reason = p["outcome"], (p.get("reason") or "").strip() or None
    against = (recommendation.outcome == APPROVE) != (outcome == "APPROVED")
    if reason is None and (outcome == "REFUSED" or against):
        text, km = "Write down the reason", "សូមសរសេរមូលហេតុ"
        raise unprocessable("REASON_REQUIRED", text, km, [{"field": "reason", "message_en": text, "message_km": km}])
    revision, case = await _present(ctx, assignment, ("REVIEWED",))
    if not revision.digest == recommendation.revision_digest == seal(revision.payload):
        raise conflict("REVISION_CHANGED", "The recommendation belongs to another content of this revision.", "អនុសាសន៍នេះជារបស់ខ្លឹមសារផ្សេងនៃកំណែនេះ។")
    if outcome == "APPROVED":
        still_open = await _findings(ctx, case.id, Finding.severity == "MANDATORY", Finding.state.in_(OPEN_FINDING))
        if still_open:
            raise conflict("FINDINGS_OPEN", "These mandatory findings are open: " + ", ".join(f.item_code for f in still_open) + ".", "ចំណុចខ្វះខាតចាំបាច់នៅមិនទាន់ដោះស្រាយ។", {"findings": [{"item_code": f.item_code, "state": f.state} for f in still_open]})
        policy = await _bound_policy(ctx, case)
        if policy is None:
            raise _needs_policy()
        await recheck_case(ctx, policy, "DECISION", p.get("basis"))
    row.state, row.outcome, row.reason, row.user_id, case.state = outcome, outcome, reason, ctx.me.id, outcome
    if outcome == "REFUSED":
        case.return_reason = reason
    await ctx.db.flush()
    more: dict[str, Any] = {}
    for step in AFTER_DECISION:
        more |= await step(ctx, row, case, revision) or {}
    await notify(ctx.db, title="Application decided", message=f"{short(case.id)} · {revision.revision_no}", href=f"/applications?id={case.id}", role_code="INTAKE_CLERK", category="intake")
    return {"decision": outcome, "application": str(case.id), "revision_no": revision.revision_no, "digest": revision.digest, "against_recommendation": against, **more}


async def _decision_extra(ctx: Ctx, row: Decision) -> dict:
    recommendation = await ctx.get(Recommendation, row.recommendation_id, "recommendation_id")
    letter = (await ctx.db.execute(select(Letter).where(Letter.decision_id == row.id).order_by(Letter.created_at.desc()).limit(1))).scalar_one_or_none()
    return {**await _examined(ctx, recommendation), "recommendation": {"outcome": recommendation.outcome, "rationale": recommendation.rationale}, "decided_at": plain(as_utc(row.decided_at)),
            **({"letter": str(letter.id), "letter_no": letter.letter_no or None, "letter_state": letter.state} if letter else {})}


register(Resource(
    path="decisions", module="rev", model=Decision, title="Decisions", ui="UI-REV-05", api=21, purpose="Require an independent approver and a reason for refusal.", patch=False,
    label=lambda r: f"{r.outcome or 'OPEN'} · {short(r.id)}", search=["reason"], states=["DRAFT", "APPROVED", "REFUSED"], duplicate="DUPLICATE_DECISION",
    place=lambda villages: Decision.recommendation_id.in_(select(Recommendation.id).where(_of_assignment(Recommendation.assignment_id)(villages))),
    fields=[F("recommendation_id", "Recommendation", ref="recommendations"), F("user_id", "Approver", ref="users", required=False, write=False), F("outcome", "Decision", options=["APPROVED", "REFUSED"], required=False, write=False),
            F("reason", "Reason", "long", required=False, write=False, listed=False)],
    before_create=_decision_create, extra=_decision_extra,
    actions=[Action("authorize", "Decide", _authorize, letter="A", states=["DRAFT"], api="API-REV-024", help="By an approver who neither submitted nor reviewed this case.",
                    params=[F("outcome", "Decision", options=["APPROVED", "REFUSED"], max=20), F("reason", "Reason", "long", required=False, help="Needed for a refusal and for a decision against the recommendation"),
                            F("basis", "Basis for keeping the earlier policy", "long", required=False, help="Only when the policy changed after the submission")])]))

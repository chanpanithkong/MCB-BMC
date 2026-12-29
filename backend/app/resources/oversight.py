"""M12 Oversight and retention."""
import uuid
from datetime import date, timedelta
from typing import Any, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import conflict, forbidden, unprocessable
from app.models.auth import Grant, Role, User
from app.models.base import as_utc, utc_now
from app.models.licensing import Letter, LetterSnapshot
from app.models.migration import SourceRow
from app.models.oversight import AccessReview, Disposal, Event, Hold, RetentionRule
from app.services.common import event_digest
from app.services.engine import Action, Ctx, F, Resource, register
from app.services.print_files import remove_documents


# ─── Events ────────────────────────────────────────────────────────────────
async def check_chain(db: AsyncSession, until: Optional[int] = None) -> Optional[int]:
    """Number of the first event that was changed, removed or put in later; None when the chain is whole."""
    before, expected, last = "", 1, 0
    while True:
        part = (await db.execute(select(Event).where(Event.seq_no > last).order_by(Event.seq_no).limit(1000))).scalars().all()
        for e in part:
            if until and e.seq_no > until:
                return None
            if e.seq_no != expected or e.previous_digest != before or e.digest != event_digest(e):
                return expected
            before, expected, last = e.digest, expected + 1, e.seq_no
        if len(part) < 1000:
            return None


async def _verify_event(ctx: Ctx, row: Event, p: dict) -> dict:
    broken = await check_chain(ctx.db, row.seq_no)
    related = (await ctx.db.execute(select(Event).where(Event.request_ref == row.request_ref).order_by(Event.seq_no).limit(50))).scalars().all()
    if broken:
        from app.api.v1.notifications import notify

        await notify(ctx.db, title="The event chain is broken", message=f"First difference at event {broken}.", severity="CRITICAL", href="/events", role_code="AUDITOR", category="incident")
    return {"intact": broken is None, "first_broken": broken, "same_request": [{"seq_no": e.seq_no, "event_type": e.event_type, "actor_ref": e.actor_ref, "object_ref": e.object_ref} for e in related]}


register(Resource(
    path="events", module="aud", model=Event, title="Events", ui="UI-AUD-01", api=1, purpose="Correlate a letter issue with decision and actor without logging national numbers.",
    label=lambda r: f"{r.seq_no} · {r.event_type}", search=["event_type", "object_ref", "actor_ref"], creatable=False, patch=False, append_only=True, states=[], order="-seq_no",
    fields=[F("seq_no", "Number", "int"), F("occurred_at", "Time", "time"), F("event_type", "Event", max=80), F("actor_ref", "Actor", max=60), F("object_ref", "Record", max=120),
            F("request_ref", "Request", listed=False), F("details", "Details", "map", listed=False), F("previous_digest", "Digest before", listed=False), F("digest", "Digest", listed=False)],
    actions=[Action("verify", "Verify", _verify_event, api="API-AUD-004", help="Checks every digest from the first event to this one.")]))


# ─── Access reviews ────────────────────────────────────────────────────────
async def _left_over_grants(ctx: Ctx, user_id: uuid.UUID) -> list[tuple[Grant, Role]]:
    user = await ctx.get(User, user_id, "user_id")
    return [(g, r) for g, r in (await ctx.db.execute(select(Grant, Role).join(Role, Role.id == Grant.role_id).where(
        Grant.user_id == user_id, Grant.state == "ACTIVE", Grant.expires_on >= ctx.today(), Grant.division_at_grant != user.division).order_by(Grant.created_at))).all()]


def _finding(g: Grant, r: Role) -> dict:
    return {"grant_id": str(g.id), "role": r.title, "district_code": g.district_code, "division_at_grant": g.division_at_grant, "expires_on": str(g.expires_on)}


async def _complete(ctx: Ctx, row: AccessReview, p: dict) -> dict:
    if row.user_id == ctx.me.id:
        raise forbidden("Nobody reviews their own access")
    found = await _left_over_grants(ctx, row.user_id)
    if found and not (p.get("notes") or row.notes):
        raise unprocessable("NOTES_REQUIRED", "Explain the decision about these grants", "សូមពន្យល់ការសម្រេចចិត្តអំពីសិទ្ធិទាំងនេះ", [{"field": "notes"}])
    if p["decision"] == "WITHDRAW":
        for g, _ in found:
            g.state, g.expires_on = "EXPIRED", min(g.expires_on, ctx.today() - timedelta(days=1))
    row.findings = [_finding(g, r) for g, r in found]
    row.reviewer_ref, row.notes, row.state = ctx.me.username, p.get("notes") or row.notes, "COMPLETED"
    row.outcome = "NO_EXCEPTIONS" if not found else "WITHDRAWN" if p["decision"] == "WITHDRAW" else "RETAINED"
    return {"exceptions": len(found), "result": row.outcome}


async def _review_extra(ctx: Ctx, row: AccessReview) -> dict:
    return {"exceptions": row.findings if row.state == "COMPLETED" else [_finding(g, r) for g, r in await _left_over_grants(ctx, row.user_id)]}


register(Resource(
    path="access-reviews", module="aud", model=AccessReview, title="Access reviews", ui="UI-AUD-02", api=5, purpose="Flag grants retained after a division transfer.",
    label=lambda r: f"#{str(r.id)[:8]}", search=["reviewer_ref", "outcome", "notes"], states=["DRAFT", "COMPLETED"],
    fields=[F("user_id", "User", ref="users", edit=False), F("reviewer_ref", "Reviewer", write=False, required=False), F("outcome", "Outcome", write=False, required=False), F("notes", "Notes", "long", required=False, listed=False)],
    extra=_review_extra,
    actions=[Action("complete", "Complete", _complete, states=["DRAFT"], api="API-AUD-009", help="Decides about grants that date from an earlier division.",
                    params=[F("decision", "Decision", options=["WITHDRAW", "RETAIN"]), F("notes", "Notes", "long", required=False)])]))


# ─── Holds ─────────────────────────────────────────────────────────────────
async def active_hold(db: AsyncSession, letter_id: uuid.UUID, today: date) -> Optional[Hold]:
    return (await db.execute(select(Hold).where(Hold.letter_id == letter_id, Hold.state == "PLACED", Hold.starts_on <= today,
                                                or_(Hold.released_on.is_(None), Hold.released_on > today)).order_by(Hold.starts_on).limit(1))).scalar_one_or_none()


async def _place(ctx: Ctx, row: Hold, p: dict) -> dict:
    row.state = "PLACED"
    return {}


async def _release(ctx: Ctx, row: Hold, p: dict) -> dict:
    row.state, row.released_on = "RELEASED", ctx.today()
    return {"reason": p["reason"]}


register(Resource(
    path="holds", module="aud", model=Hold, title="Holds", ui="UI-AUD-03", api=10, purpose="Prevent disposal during an active records hold.",
    label=lambda r: f"{r.starts_on} · {r.reason[:60]}", search=["reason"], states=["DRAFT", "PLACED", "RELEASED"],
    fields=[F("letter_id", "Letter", ref="letters", edit=False), F("reason", "Reason", "long"), F("starts_on", "From", "day"), F("released_on", "Released on", "day", required=False, write=False)],
    actions=[Action("place", "Place", _place, states=["DRAFT"], api="API-AUD-014", help="From now on nothing of this letter is removed."),
             Action("release", "Release", _release, states=["PLACED"], params=[F("reason", "Reason", "long")])]))


# ─── Retention rules ───────────────────────────────────────────────────────
KINDS = {"LETTER_SNAPSHOT": "letter_snapshots", "SOURCE_ROW": "source_rows"}


async def _publish_rule(ctx: Ctx, row: RetentionRule, p: dict) -> dict:
    missing = [n for n in ("duration_days", "basis_ref") if not getattr(row, n)]
    if missing:
        raise unprocessable("RETENTION_INCOMPLETE", "Enter an approved duration and its basis. Until then nothing is deleted.", "សូមបញ្ចូលរយៈពេលដែលបានអនុម័ត និងមូលដ្ឋាន។ មុននោះគ្មានអ្វីត្រូវបានលុបទេ។", [{"field": n} for n in missing])
    before = (await ctx.db.execute(select(RetentionRule).where(RetentionRule.record_kind == row.record_kind, RetentionRule.state == "PUBLISHED", RetentionRule.id != row.id))).scalars().all()
    for old in before:
        old.state = "SUPERSEDED"
    row.state = "PUBLISHED"
    return {"replaced": len(before)}


register(Resource(
    path="retention-rules", module="aud", model=RetentionRule, title="Retention rules", ui="UI-AUD-04", api=15, purpose="Disable automatic deletion until a retention schedule is approved.",
    label=lambda r: r.record_kind if r.duration_days is None else f"{r.record_kind} · {r.duration_days}", search=["record_kind", "basis_ref"], states=["DRAFT", "PUBLISHED", "SUPERSEDED"],
    fields=[F("record_kind", "Kind of record", options=list(KINDS), max=30), F("duration_days", "Keep for (days)", "int", required=False, min=1), F("basis_ref", "Legal basis", required=False)],
    actions=[Action("publish", "Publish", _publish_rule, states=["DRAFT"], api="API-AUD-019", help="Only a published rule with a duration lets records be scheduled for removal.")]))


# ─── Disposals ─────────────────────────────────────────────────────────────
async def published_rule(db: AsyncSession, kind: str) -> Optional[RetentionRule]:
    return (await db.execute(select(RetentionRule).where(RetentionRule.record_kind == kind, RetentionRule.state == "PUBLISHED", RetentionRule.duration_days.is_not(None)))).scalars().first()


def _expired_objects(kind: str, days: int):
    limit = utc_now() - timedelta(days=days)
    if kind == "LETTER_SNAPSHOT":
        return select(LetterSnapshot.id).join(Letter, Letter.id == LetterSnapshot.letter_id).where(LetterSnapshot.disposed.is_(False), func.coalesce(Letter.issued_at, LetterSnapshot.created_at) < limit)
    return select(SourceRow.id).where(SourceRow.payload_encrypted.is_not(None), SourceRow.created_at < limit)


async def schedule_disposals(db: AsyncSession) -> int:
    """Housekeeping of one authority. Without a published duration this schedules nothing (FR-117)."""
    planned = 0
    for kind, table in KINDS.items():
        rule = await published_rule(db, kind)
        if rule is None:
            continue
        known = set((await db.execute(select(Disposal.object_ref).where(or_(Disposal.retention_rule_id == rule.id, Disposal.state == "SCHEDULED")))).scalars())
        for object_id in (await db.execute(_expired_objects(kind, rule.duration_days).limit(5000))).scalars():
            ref = f"{table}:{object_id}"
            if ref not in known:
                db.add(Disposal(retention_rule_id=rule.id, object_ref=ref, state="SCHEDULED"))
                planned += 1
    await db.flush()
    return planned


async def _load_object(ctx: Ctx, object_ref: str) -> tuple[str, Any]:
    table, _, key = object_ref.partition(":")
    kind = next((k for k, t in KINDS.items() if t == table), None)
    try:
        row = await ctx.get(LetterSnapshot if table == "letter_snapshots" else SourceRow, uuid.UUID(key), "object_ref") if kind else None
    except ValueError:
        row = None
    if row is None:
        raise unprocessable("UNKNOWN_REFERENCE", "Write the record as letter_snapshots:<id> or source_rows:<id>", "សូមសរសេរកំណត់ត្រាជា letter_snapshots:<id> ឬ source_rows:<id>", [{"field": "object_ref"}])
    return kind, row


async def _still_due(ctx: Ctx, kind: str, object_id: uuid.UUID, rule: RetentionRule) -> bool:
    if rule.state != "PUBLISHED" or rule.record_kind != kind or not rule.duration_days:
        return False
    return (await ctx.db.execute(_expired_objects(kind, rule.duration_days).where((LetterSnapshot if kind == "LETTER_SNAPSHOT" else SourceRow).id == object_id))).first() is not None


async def _plan(ctx: Ctx, data: dict) -> None:
    kind, row = await _load_object(ctx, data["object_ref"])
    if not await _still_due(ctx, kind, row.id, await ctx.get(RetentionRule, data["retention_rule_id"], "retention_rule_id")):
        raise conflict("RETENTION_NOT_OVER", "The published retention period of this record is not over.", "រយៈពេលរក្សាទុកដែលបានផ្សាយនៃកំណត់ត្រានេះមិនទាន់ផុតទេ។")


async def _confirm(ctx: Ctx, row: Disposal, p: dict) -> dict:
    """BR-AUD-03, FR-119: hold and period are checked again in the transaction that removes the contents."""
    if row.created_by == ctx.me.id:
        raise forbidden("A second person confirms the removal")
    kind, target = await _load_object(ctx, row.object_ref)
    rule = await ctx.get(RetentionRule, row.retention_rule_id, "retention_rule_id")
    if kind == "LETTER_SNAPSHOT":
        await ctx.db.execute(select(Letter.id).where(Letter.id == target.letter_id).with_for_update())
        hold = await active_hold(ctx.db, target.letter_id, ctx.today())
        if hold:
            row.state, row.hold_id = "CANCELLED", hold.id
            return {"removed": False, "reason": "HOLD", "hold_id": str(hold.id)}
    if not await _still_due(ctx, kind, target.id, rule):
        row.state = "CANCELLED"
        return {"removed": False, "reason": "RETENTION_NOT_OVER"}
    if kind == "LETTER_SNAPSHOT":
        await remove_documents(ctx.db, letters=[target.letter_id])      # the certificate shows the same contents
        target.payload_json, target.disposed = {}, True
    else:
        target.payload_encrypted = None
    row.state, row.authorized_by = "REMOVED", ctx.me.username
    return {"removed": True}


register(Resource(
    path="disposals", module="aud", model=Disposal, title="Disposals", ui="UI-AUD-05", api=20, purpose="Recheck active holds immediately before removal.",
    label=lambda r: r.object_ref, search=["object_ref", "authorized_by"], patch=False, states=["SCHEDULED", "REMOVED", "CANCELLED"], initial_state="SCHEDULED", duplicate="DUPLICATE_DISPOSAL",
    fields=[F("retention_rule_id", "Retention rule", ref="retention-rules"), F("object_ref", "Record", max=120, help="letter_snapshots:<id> or source_rows:<id>"),
            F("authorized_by", "Confirmed by", required=False, write=False), F("hold_id", "Hold", ref="holds", required=False, write=False)],
    before_create=_plan,
    actions=[Action("confirm", "Confirm removal", _confirm, states=["SCHEDULED"], api="API-AUD-023", help="Checks holds and the period again, then removes the contents for good. The digest stays.")]))

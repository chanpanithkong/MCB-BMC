"""M15 Privacy and data governance."""
import hashlib
import json
import logging
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException, conflict, forbidden, unprocessable
from app.core.rbac import ROLE_DEFINITIONS
from app.core.security import digest, new_opaque_token
from app.models.auth import Role
from app.models.base import as_utc, utc_now
from app.models.jurisdiction import Jurisdiction
from app.models.languages import NameForm
from app.models.licensing import Address, Alias, Application, Assignment, Correction, Customer, Decision, DuplicateCase, Evidence, Finding, Identity, Letter, LetterSnapshot, OperationYear, Recommendation, Submission
from app.models.privacy import DataPolicy, Disclosure, DocumentAmendment, ErasureJob, PrivacyCase, ResidencyRule
from app.resources.oversight import _expired_objects, active_hold, published_rule
from app.services.common import emit_event
from app.services.storage_service import delete_object
from app.services.engine import Action, Ctx, F, Resource, plain, register
from app.services.policy import business_deadline
from app.services.print_files import remove_documents

logger = logging.getLogger("app.privacy")
FIELD_NAME = r"^[a-z][a-z0-9_]{1,59}$"
# A person named in somebody else's file is never part of the copy for the applicant (AC-147)
OTHER_PEOPLE = ("witness", "guarantor", "referee")


# ─── Data policies ─────────────────────────────────────────────────────────
async def _policy_fields(ctx: Ctx, data: dict, row: DataPolicy | None = None) -> None:
    import re

    for name in ("field_scope", "required_fields"):
        if name in data:
            data[name] = sorted({f.strip() for f in data[name] or []})
            wrong = [f for f in data[name] if not re.match(FIELD_NAME, f)]
            if wrong:
                raise unprocessable("ERR_VALIDATION_FAILED", f"{wrong[0]} is not a field name such as given_en", details=[{"field": name}])
    if data.get("allowed_roles") is not None:
        known = set((await ctx.db.execute(select(Role.code))).scalars()) | set(ROLE_DEFINITIONS)
        unknown = set(data["allowed_roles"]) - known
        if unknown:
            raise unprocessable("ERR_VALIDATION_FAILED", f"Unknown role: {', '.join(sorted(unknown))}", details=[{"field": "allowed_roles"}])


async def _policy_update(ctx: Ctx, row: DataPolicy, data: dict) -> None:
    await _policy_fields(ctx, data, row)


async def _publish_policy(ctx: Ctx, row: DataPolicy, p: dict) -> dict:
    missing = [n for n in ("purpose_code", "basis_ref", "field_scope", "allowed_roles", "retention_trigger", "duration_days") if not getattr(row, n)]
    if missing:
        raise unprocessable("BASIS_REQUIRED", "A field may only be collected with purpose, legal basis, roles and retention", "អាចប្រមូលទិន្នន័យបានតែនៅពេលមានគោលបំណង មូលដ្ឋានច្បាប់ តួនាទី និងរយៈពេលរក្សាទុក", [{"field": n} for n in missing])
    outside = sorted(set(row.required_fields) - set(row.field_scope))
    if outside:
        raise conflict("REQUIRED_FIELD_NOT_APPROVED", f"Required but not approved: {', '.join(outside)}", "មានទិន្នន័យចាំបាច់ដែលមិនទាន់អនុម័ត។", {"fields": outside})
    for old in (await ctx.db.execute(select(DataPolicy).where(DataPolicy.jurisdiction_id == row.jurisdiction_id, DataPolicy.purpose_code == row.purpose_code, DataPolicy.state == "PUBLISHED", DataPolicy.id != row.id))).scalars():
        old.state = "SUPERSEDED"
    row.state = "PUBLISHED"
    return {"fields": len(row.field_scope)}


async def approved_fields(db: AsyncSession, jurisdiction_id: uuid.UUID, purpose: Optional[str] = None) -> dict[str, dict[str, Any]]:
    """What intake, API and analytics may know (BR-GOV-01). M03 to M05 build their forms from it."""
    stmt = select(DataPolicy).where(DataPolicy.jurisdiction_id == jurisdiction_id, DataPolicy.state == "PUBLISHED").order_by(DataPolicy.purpose_code)
    if purpose:
        stmt = stmt.where(DataPolicy.purpose_code == purpose)
    found: dict[str, dict[str, Any]] = {}
    for policy in (await db.execute(stmt)).scalars():
        for name in policy.field_scope:
            entry = found.setdefault(name, {"field": name, "required": False, "purposes": [], "roles": set()})
            entry["purposes"].append(policy.purpose_code)
            entry["required"] |= name in policy.required_fields
            entry["roles"] |= set(policy.allowed_roles)
    return {k: {**v, "roles": sorted(v["roles"])} for k, v in sorted(found.items())}


register(Resource(
    path="data-policies", module="gov", model=DataPolicy, title="Data policies", ui="UI-GOV-01", api=1, purpose="Associate each collected field with an approved purpose, role scope and retention trigger.",
    label=lambda r: r.purpose_code, search=["purpose_code", "basis_ref", "field_scope"], states=["DRAFT", "PUBLISHED", "SUPERSEDED"],
    fields=[F("jurisdiction_id", "Office", ref="jurisdictions", edit=False), F("purpose_code", "Purpose", pattern=r"^[A-Z][A-Z0-9_]{1,39}$", max=40, help="Capital letters, such as LICENSING"),
            F("field_scope", "Approved fields", "tags", help="Field names such as given_en"), F("required_fields", "Required fields", "tags", required=False, listed=False), F("allowed_roles", "Roles", "tags", listed=False),
            F("retention_trigger", "Retention starts at", options=["LICENCE_END", "CASE_CLOSED", "COLLECTED"], max=40), F("duration_days", "Keep for (days)", "int", min=1), F("basis_ref", "Legal basis", required=False)],
    before_create=_policy_fields, before_update=_policy_update,
    actions=[Action("publish", "Publish", _publish_policy, states=["DRAFT"], api="API-GOV-005", help="Intake offers only fields of published policies.")]))


# ─── Residency rules ───────────────────────────────────────────────────────
DATASETS = ["primary", "objects", "logs", "queues", "backups"]


async def region_refusal(db: AsyncSession, dataset: str, region: str, jurisdiction_id: Optional[uuid.UUID] = None) -> Optional[str]:
    """None when every enforced rule permits the region; else the reason. No rule means no permission (SEC-41)."""
    stmt = select(ResidencyRule).where(ResidencyRule.state == "ENFORCED", ResidencyRule.dataset_type == dataset, ResidencyRule.effective_at <= utc_now())
    if jurisdiction_id:
        stmt = stmt.where(ResidencyRule.jurisdiction_id == jurisdiction_id)
    rules = (await db.execute(stmt)).scalars().all()
    if not rules:
        return f"No enforced rule for {dataset}"
    denied = next((r for r in rules if region not in r.allowed_regions), None)
    return f"{region} is not permitted for {dataset} (rule {str(denied.id)[:8]})" if denied else None


async def report_region(db: AsyncSession, reason: str, actor: str, object_ref: str) -> None:
    from app.api.v1.notifications import notify

    await emit_event(db, "residency.denied", object_ref, actor, {"reason": reason})
    await notify(db, title="Data location refused", message=reason, severity="CRITICAL", href="/residency-rules", role_code="PRIVACY_OFFICER", category="privacy")


def region_denied(reason: str) -> AppException:
    return AppException(403, "REGION_DENIED", f"{reason}. Nothing was written.", "ទីតាំងនេះមិនត្រូវបានអនុញ្ញាតទេ។ គ្មានអ្វីត្រូវបានសរសេរទេ។")


async def _regions(ctx: Ctx, data: dict, row=None) -> None:
    if data.get("allowed_regions") is not None:
        data["allowed_regions"] = sorted({r.strip() for r in data["allowed_regions"] if r.strip()})


async def _regions_update(ctx: Ctx, row: ResidencyRule, data: dict) -> None:
    await _regions(ctx, data)


async def _enforce(ctx: Ctx, row: ResidencyRule, p: dict) -> dict:
    if not row.allowed_regions:
        raise unprocessable("ERR_VALIDATION_FAILED", "Name at least one permitted region", "សូមបញ្ជាក់តំបន់ដែលអនុញ្ញាតយ៉ាងហោចណាស់មួយ", [{"field": "allowed_regions"}])
    for old in (await ctx.db.execute(select(ResidencyRule).where(ResidencyRule.jurisdiction_id == row.jurisdiction_id, ResidencyRule.dataset_type == row.dataset_type, ResidencyRule.state == "ENFORCED", ResidencyRule.id != row.id))).scalars():
        old.state = "SUPERSEDED"
    row.state = "ENFORCED"
    here = get_settings().DATA_REGIONS.get(row.dataset_type)
    return {"present_region": here, "present_region_permitted": here in row.allowed_regions if here else None}


async def _check_region(ctx: Ctx, row: ResidencyRule, p: dict) -> dict:
    if p["region"] not in row.allowed_regions:
        reason = f"{p['region']} is not permitted for {row.dataset_type} (rule {str(row.id)[:8]})"
        await report_region(ctx.db, reason, ctx.me.username, f"residency_rules:{row.id}")
        await ctx.fail_after_saving(region_denied(reason))
    return {"region": p["region"], "permitted": True}


register(Resource(
    path="residency-rules", module="gov", model=ResidencyRule, title="Residency rules", ui="UI-GOV-02", api=6, purpose="Apply approved location restrictions to primary storage, object copies, logs, queues and backups.",
    label=lambda r: f"{r.dataset_type}: {', '.join(r.allowed_regions)}", search=["dataset_type", "provider_ref", "allowed_regions"], states=["DRAFT", "ENFORCED", "SUPERSEDED"],
    fields=[F("jurisdiction_id", "Office", ref="jurisdictions", edit=False), F("dataset_type", "Data", options=DATASETS, max=20), F("allowed_regions", "Permitted regions", "tags", help="Such as KH-PNH"), F("provider_ref", "Provider"), F("effective_at", "In force from", "time")],
    before_create=_regions, before_update=_regions_update,
    actions=[Action("enforce", "Enforce", _enforce, states=["DRAFT"], api="API-GOV-010"),
             Action("check", "Check a region", _check_region, states=["ENFORCED"], params=[F("region", "Region", max=30)], help="Refuses and reports a region that is not permitted.")]))


# ─── Privacy cases ─────────────────────────────────────────────────────────
async def _receive(ctx: Ctx, data: dict) -> None:
    office = await ctx.get(Jurisdiction, data["jurisdiction_id"], "jurisdiction_id")
    received = data.get("received_at") or utc_now()
    if as_utc(received) > utc_now():
        raise unprocessable("ERR_VALIDATION_FAILED", "The day of receipt cannot be in the future", "ថ្ងៃទទួលមិនអាចនៅអនាគតទេ", [{"field": "received_at"}])
    data["received_at"] = received
    data["deadline_at"] = business_deadline(as_utc(received), office.privacy_response_days, ZoneInfo(office.time_zone), office.weekend_days, office.holidays)
    data["reviewer_ref"] = ctx.me.id


STEPS = {"VERIFY": ("RECEIVED", "VERIFIED"), "DECIDE": ("VERIFIED", "DECIDED"), "DELIVER": ("DECIDED", "DELIVERED"), "CLOSE": ("DELIVERED", "CLOSED"), "REFUSE": ("RECEIVED", "CLOSED")}


async def _review(ctx: Ctx, row: PrivacyCase, p: dict) -> dict:
    need, following = STEPS[p["step"]]
    if row.state != need:
        raise conflict("INVALID_STATE", f"This step needs the state {need}, the case is {row.state}.", "ជំហាននេះមិនអាចធ្វើបានក្នុងស្ថានភាពបច្ចុប្បន្នទេ។", {"state": row.state, "allowed": [need]})
    outcome: dict[str, Any] = {"step": p["step"]}

    def ask(name: str, text: str, km: str) -> str:
        if not p.get(name):
            raise unprocessable("ERR_VALIDATION_FAILED", text, km, [{"field": name}])
        return p[name]

    if p["step"] == "VERIFY":
        row.requester_evidence = ask("evidence", "Name the evidence that proves who is asking", "សូមបញ្ជាក់ភស្តុតាងអត្តសញ្ញាណអ្នកស្នើសុំ")
        row.verified_at = utc_now()
    elif p["step"] in ("DECIDE", "REFUSE"):
        row.decision_ref = ask("decision_ref", "Enter the reference of the decision", "សូមបញ្ចូលលេខយោងសេចក្តីសម្រេច")
        if p["step"] == "DECIDE" and row.request_type == "CORRECTION" and p.get("letter_snapshot_id"):
            sealed = await ctx.get(LetterSnapshot, p["letter_snapshot_id"], "letter_snapshot_id")
            letter = await ctx.get(Letter, sealed.letter_id, "letter_snapshot_id")
            if letter.customer_id != row.customer_id:
                raise unprocessable("WRONG_PERSON", "This letter belongs to another applicant", "លិខិតនេះជារបស់អ្នកស្នើសុំផ្សេង", [{"field": "letter_snapshot_id"}])
            amendment = DocumentAmendment(privacy_case_id=row.id, letter_snapshot_id=sealed.id, original_digest=sealed.digest, correction=ask("correction", "Write the corrected spelling", "សូមសរសេរអក្ខរាវិរុទ្ធដែលបានកែ"), state="RECORDED")
            ctx.db.add(amendment)
            await ctx.db.flush()
            outcome |= {"amendment_id": str(amendment.id), "original_digest": sealed.digest}
    row.state = following
    return outcome


async def _case_extra(ctx: Ctx, row: PrivacyCase) -> dict:
    office = await ctx.get(Jurisdiction, row.jurisdiction_id, "jurisdiction_id")
    amendments = (await ctx.db.execute(select(DocumentAmendment).where(DocumentAmendment.privacy_case_id == row.id))).scalars()
    return {"deadline_local": as_utc(row.deadline_at).astimezone(ZoneInfo(office.time_zone)).date().isoformat(), "overdue": row.state not in ("DELIVERED", "CLOSED") and as_utc(row.deadline_at) < utc_now(),
            "amendments": [{"original_digest": a.original_digest, "letter_snapshot_id": str(a.letter_snapshot_id)} for a in amendments] if row.verified_at else []}


def _hide_case(me, row: PrivacyCase, item: dict) -> None:
    if row.verified_at is None:      # nobody learns whose file it is before the person has proven who they are
        item["customer_id_label"] = f"#{str(row.customer_id)[:8]}"
    if not me.has_permission("gov", "M"):
        item["requester_evidence"] = "•••" if row.requester_evidence else None
        item["customer_id_label"] = f"#{str(row.customer_id)[:8]}"


register(Resource(
    path="privacy-cases", module="gov", model=PrivacyCase, title="Privacy cases", ui="UI-GOV-03", api=11, purpose="Verify the requester and compute the review deadline using the approved local calendar.",
    label=lambda r: f"{r.request_type} · #{str(r.id)[:8]}", search=["request_type", "decision_ref"], editable=["RECEIVED"], states=["RECEIVED", "VERIFIED", "DECIDED", "DELIVERED", "CLOSED"], initial_state="RECEIVED", order="deadline_at",
    fields=[F("customer_id", "Applicant", ref="customers", edit=False), F("jurisdiction_id", "Office", ref="jurisdictions", edit=False), F("request_type", "Request", options=["ACCESS", "CORRECTION", "ERASURE", "OBJECTION"], max=20),
            F("received_at", "Received", "time", required=False, edit=False, help="Now when empty"), F("deadline_at", "Answer until", "time", write=False), F("verified_at", "Verified", "time", required=False, write=False, listed=False),
            F("requester_evidence", "Evidence of the requester", required=False, write=False, listed=False), F("decision_ref", "Decision", required=False, write=False)],
    before_create=_receive, extra=_case_extra, hide=_hide_case,
    actions=[Action("review", "Next step", _review, states=["RECEIVED", "VERIFIED", "DECIDED", "DELIVERED"], api="API-GOV-015", help="Verify the person, decide, deliver, close. An issued letter stays as it is; a correction is recorded next to it.",
                    params=[F("step", "Step", options=list(STEPS)), F("evidence", "Evidence of the requester", required=False), F("decision_ref", "Decision", required=False),
                            F("letter_snapshot_id", "Issued letter to correct", ref="letter-snapshots", required=False), F("correction", "Corrected spelling", "long", required=False)])]))


# ─── Disclosures ───────────────────────────────────────────────────────────
CUSTOMER_FIELDS = ("family_kh", "given_kh", "family_en", "given_en", "dob", "gender", "nationality", "phone")


async def _build_manifest(ctx: Ctx, data: dict) -> None:
    case = await ctx.get(PrivacyCase, data["privacy_case_id"], "privacy_case_id")
    if case.state not in ("DECIDED", "DELIVERED"):
        raise conflict("CASE_NOT_DECIDED", "Verify and decide the privacy case first.", "សូមផ្ទៀងផ្ទាត់ និងសម្រេចករណីឯកជនភាពជាមុនសិន។")
    approved = await approved_fields(ctx.db, case.jurisdiction_id, data["purpose_code"])
    if not approved:
        raise conflict("NO_DATA_POLICY", "No published data policy covers this purpose.", "មិនមានគោលនយោបាយទិន្នន័យដែលបានផ្សាយសម្រាប់គោលបំណងនេះទេ។")
    fields, withheld = [], []
    for name in sorted(set(data["requested_fields"])):
        reason = "OTHER_PERSON" if name.startswith(OTHER_PEOPLE) else "NOT_APPROVED" if name not in approved else "NOT_HELD" if name not in CUSTOMER_FIELDS else None
        withheld.append({"field": name, "reason": reason}) if reason else fields.append(name)
    data["manifest"] = {"fields": fields, "withheld": withheld}
    data["manifest_digest"] = hashlib.sha256(json.dumps([str(case.id), data["purpose_code"], data["recipient_ref"], data["manifest"]], sort_keys=True).encode()).hexdigest()


async def _release_data(ctx: Ctx, row: Disclosure, p: dict) -> dict:
    if row.created_by == ctx.me.id:
        raise forbidden("A second privacy officer releases the data")
    if not row.manifest["fields"]:
        raise conflict("NOTHING_TO_RELEASE", "Every requested field is withheld.", "គ្រប់ទិន្នន័យដែលបានស្នើត្រូវបានរក្សាទុក។")
    token = new_opaque_token()
    row.grant_digest, row.expires_at, row.released_by, row.state = digest(token), utc_now() + timedelta(minutes=min(p.get("minutes") or 15, 15)), ctx.me.id, "RELEASED"
    return {"expires_at": row.expires_at.isoformat(), "fields": row.manifest["fields"], "private": {"collect_token": token}}


async def collect(db: AsyncSession, token: str) -> dict[str, Any]:
    """The recipient, without an account. One retrieval inside the period; every later try is refused and recorded (FR-148)."""
    from app.core import tenancy

    row = (await db.execute(select(Disclosure).where(Disclosure.grant_digest == digest(token)).with_for_update())).scalar_one_or_none()
    if row is None:
        raise AppException(404, "ERR_NOT_FOUND", "This link is not valid.", "តំណនេះមិនត្រឹមត្រូវទេ។")
    await tenancy.bind(db, "tenant", row.tenant_id)
    if row.consumed_at is not None or row.state != "RELEASED" or as_utc(row.expires_at) <= utc_now():
        await emit_event(db, "disclosures.denied", f"disclosures:{row.id}", "recipient", {"reason": "CONSUMED" if row.consumed_at else "EXPIRED"})
        await db.commit()
        raise AppException(410, "GRANT_CONSUMED", "This link was used already or has run out.", "តំណនេះត្រូវបានប្រើរួចហើយ ឬផុតកំណត់។")
    case = (await db.execute(select(PrivacyCase).where(PrivacyCase.id == row.privacy_case_id))).scalar_one()
    customer = (await db.execute(select(Customer).where(Customer.id == case.customer_id))).scalar_one()
    row.consumed_at, row.state = utc_now(), "CONSUMED"
    await emit_event(db, "disclosures.collected", f"disclosures:{row.id}", "recipient", {"manifest_digest": row.manifest_digest})
    values = {name: plain(getattr(customer, name)) for name in row.manifest["fields"]}
    await db.commit()
    return {"purpose": row.purpose_code, "fields": values, "withheld": row.manifest["withheld"], "manifest_digest": row.manifest_digest}


def _hide_disclosure(me, row: Disclosure, item: dict) -> None:
    if not me.has_permission("gov", "M"):
        item["recipient_ref"] = "•••"


async def _disclosure_extra(ctx: Ctx, row: Disclosure) -> dict:
    return {"manifest": row.manifest}


register(Resource(
    path="disclosures", module="gov", model=Disclosure, title="Disclosures", ui="UI-GOV-04", api=16, purpose="Release only fields approved for the verified recipient through a short-lived grant.",
    label=lambda r: f"{r.purpose_code} · #{str(r.id)[:8]}", search=["purpose_code", "manifest_digest"], patch=False, states=["DRAFT", "RELEASED", "CONSUMED", "WITHDRAWN"],
    fields=[F("privacy_case_id", "Privacy case", ref="privacy-cases"), F("purpose_code", "Purpose", max=40), F("recipient_ref", "Recipient"), F("requested_fields", "Requested fields", "tags", listed=False, help="Field names such as given_en"),
            F("manifest_digest", "Manifest digest", write=False, listed=False), F("expires_at", "Link works until", "time", required=False, write=False), F("consumed_at", "Collected", "time", required=False, write=False), F("released_by", "Released by", ref="users", required=False, write=False, listed=False)],
    before_create=_build_manifest, hide=_hide_disclosure, extra=_disclosure_extra,
    actions=[Action("release-data", "Release", _release_data, letter="A", states=["DRAFT"], api="API-GOV-019", keep_answer=False, params=[F("minutes", "Link works for (minutes)", options=None, kind="int", min=1, default=15)],
                    help="By a second privacy officer. The link is shown once and works once, for 15 minutes at most.")]))


# ─── Erasure jobs ──────────────────────────────────────────────────────────
ERASABLE = {"customers": Customer, "letter_snapshots": LetterSnapshot, "name_forms": NameForm}


def _split(ref: str) -> tuple[Any, uuid.UUID]:
    table, _, key = ref.partition(":")
    try:
        return ERASABLE[table], uuid.UUID(key)
    except (KeyError, ValueError):
        raise unprocessable("UNKNOWN_REFERENCE", f"{ref} is not a record such as customers:<id>", details=[{"field": "object_refs"}])


async def _plan_erasure(ctx: Ctx, data: dict) -> None:
    case = await ctx.get(PrivacyCase, data["privacy_case_id"], "privacy_case_id")
    if case.request_type != "ERASURE" or case.state not in ("DECIDED", "DELIVERED"):
        raise conflict("CASE_NOT_DECIDED", "Erasure needs a decided privacy case of the kind ERASURE.", "ការលុបត្រូវមានករណីឯកជនភាពប្រភេទលុបដែលបានសម្រេចរួច។")
    data["object_refs"] = list(dict.fromkeys(r.strip() for r in data["object_refs"] if r.strip()))
    if not data["object_refs"]:
        raise unprocessable("ERR_VALIDATION_FAILED", "Name at least one record", details=[{"field": "object_refs"}])
    for ref in data["object_refs"]:
        model, key = _split(ref)
        row = await ctx.get(model, key, "object_refs")
        owner = row.id if model is Customer else row.customer_id if model is NameForm else (await ctx.get(Letter, row.letter_id, "object_refs")).customer_id
        if owner != case.customer_id:
            raise unprocessable("WRONG_PERSON", f"{ref} belongs to another applicant", "កំណត់ត្រានេះជារបស់អ្នកស្នើសុំផ្សេង", [{"field": "object_refs"}])


async def _obstacle(ctx: Ctx, model, row) -> Optional[dict]:
    letters = [row.letter_id] if model is LetterSnapshot else list((await ctx.db.execute(select(Letter.id).where(Letter.customer_id == (row.id if model is Customer else row.customer_id)))).scalars())
    for letter_id in letters:
        hold = await active_hold(ctx.db, letter_id, ctx.today())
        if hold:
            return {"result": "DEFERRED", "reason": "HOLD", "hold_id": str(hold.id)}
    if model is LetterSnapshot:
        rule = await published_rule(ctx.db, "LETTER_SNAPSHOT")
        due = rule and (await ctx.db.execute(_expired_objects("LETTER_SNAPSHOT", rule.duration_days).where(LetterSnapshot.id == row.id))).first()
        return None if due or row.disposed else {"result": "DEFERRED", "reason": "RETENTION"}
    running = await ctx.db.scalar(select(func.count(Letter.id)).join(OperationYear, OperationYear.id == Letter.operation_year_id).where(Letter.id.in_(letters), or_(OperationYear.closes_on >= ctx.today(), OperationYear.year_value >= str(ctx.today().year))))
    return {"result": "DEFERRED", "reason": "LICENCE_RUNNING"} if running else None


async def erase(db: AsyncSession, ref: str) -> bool:
    """Removes the personal data, keeps the empty row so that other records still point somewhere. True if there was something."""
    model, key = _split(ref)
    row = (await db.execute(select(model).where(model.id == key))).scalar_one_or_none()
    if row is None:
        return False
    if model is LetterSnapshot:
        await remove_documents(db, letters=[row.letter_id])
        found, row.payload_json, row.disposed = bool(row.payload_json), {}, True
        return found
    if model is NameForm:
        await db.delete(row)
        return True
    found = row.erased_at is None or any(getattr(row, f) is not None for f in CUSTOMER_FIELDS)
    for name in CUSTOMER_FIELDS:
        setattr(row, name, None)
    row.erased_at = row.erased_at or utc_now()
    cases = select(Application.id).where(Application.customer_id == key)
    for item in (await db.execute(select(Evidence).where(Evidence.application_id.in_(cases), Evidence.state != "ERASED"))).scalars():
        if item.object_key and not await delete_object(item.object_key, item.storage):
            raise conflict("FILE_STORE_UNAVAILABLE", "The file store does not answer, so nothing was erased. Try again.", "កន្លែងរក្សាទុកឯកសារមិនឆ្លើយតប។ គ្មានអ្វីត្រូវបានលុបទេ។")
        item.object_key, item.file_name, item.reject_reason, item.state, found = "", None, None, "ERASED", True
    found = bool(await remove_documents(db, cases=cases)) or found      # printed request forms and receipts
    for item in (await db.execute(select(Submission).where(Submission.application_id.in_(cases), Submission.state != "ERASED"))).scalars():
        item.payload, item.note, item.state, found = {}, None, "ERASED", True      # the digest stays as proof of what was there
    for item in (await db.execute(select(DuplicateCase).where(or_(DuplicateCase.customer_id == key, DuplicateCase.other_ref == key)))).scalars():
        item.reason, item.notes = "•••", None
    reviews = select(Assignment.id).join(Submission, Submission.id == Assignment.submission_id).where(Submission.application_id.in_(cases))
    for table, column, texts in ((Assignment, Assignment.id.in_(reviews), ["return_reason"]), (Finding, Finding.assignment_id.in_(reviews), ["note"]), (Recommendation, Recommendation.assignment_id.in_(reviews), ["rationale"]),
                                 (Correction, Correction.finding_id.in_(select(Finding.id).where(Finding.assignment_id.in_(reviews))), ["response"]),
                                 (Decision, Decision.recommendation_id.in_(select(Recommendation.id).where(Recommendation.assignment_id.in_(reviews))), ["reason"]), (Application, Application.customer_id == key, ["return_reason"])):
        for item in (await db.execute(select(table).where(column))).scalars():      # free text may name the person
            for name in texts:
                setattr(item, name, "•••" if getattr(item, name) else getattr(item, name))
    for child in (Identity, Address, NameForm, Alias):
        for item in (await db.execute(select(child).where(child.customer_id == key))).scalars():
            await db.delete(item)
            found = True
    return found


def _ledger(tenant_id: uuid.UUID) -> Path:
    return Path(get_settings().ERASURE_LEDGER_DIR) / f"{tenant_id}.jsonl"


async def reapply_erasures(db: AsyncSession, tenant_id: uuid.UUID) -> int:
    """After a restore: everything erased since that backup is erased again before anybody can search (FR-150)."""
    path, again = _ledger(tenant_id), 0
    if not path.exists():
        return 0
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            refs = json.loads(line)["refs"]
        except (ValueError, KeyError):
            logger.error("Unreadable line in the erasure ledger")
            continue
        for ref in refs:
            model, key = _split(ref)
            row = (await db.execute(select(model).where(model.id == key))).scalar_one_or_none()
            clean = row is None or (row.disposed and not row.payload_json if model is LetterSnapshot else model is Customer and row.erased_at is not None and all(getattr(row, f) is None for f in CUSTOMER_FIELDS))
            if not clean:
                again += await erase(db, ref)
    if again:
        await emit_event(db, "erasure_jobs.reapplied", "erasure_jobs:ledger", "system", {"records": again})
    await db.flush()
    return again


async def _execute(ctx: Ctx, row: ErasureJob, p: dict) -> dict:
    if row.created_by == ctx.me.id:
        raise forbidden("A second person executes the erasure")
    if as_utc(row.scheduled_at) > utc_now():
        raise conflict("NOT_YET_DUE", "The planned time has not come yet.", "មិនទាន់ដល់ពេលវេលាដែលបានគ្រោងទេ។")
    manifest, removed, first_hold = [], [], None
    done = {m["object_ref"]: m for m in row.manifest or [] if m["result"] == "REMOVED"}
    for ref in row.object_refs:
        if ref in done:
            manifest.append(done[ref])
            continue
        model, key = _split(ref)
        target = (await ctx.db.execute(select(model).where(model.id == key).with_for_update())).scalar_one_or_none()
        obstacle = await _obstacle(ctx, model, target) if target is not None else None
        if obstacle:
            first_hold = first_hold or obstacle.get("hold_id")
            manifest.append({"object_ref": ref, **obstacle})
            continue
        await erase(ctx.db, ref)
        removed.append(ref)
        manifest.append({"object_ref": ref, "result": "REMOVED"})
    row.manifest = manifest
    row.hold_id = uuid.UUID(first_hold) if first_hold else None
    row.outcome = "COMPLETE" if all(m["result"] == "REMOVED" for m in manifest) else "PARTIAL"
    row.state = "EXECUTED" if row.outcome == "COMPLETE" else "PARTIAL"
    row.proof_ref = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    await ctx.db.flush()
    if removed:      # outside the database, because a restored backup knows nothing about this erasure
        path = _ledger(ctx.tenant.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"job": str(row.id), "at": utc_now().isoformat(), "refs": removed}) + "\n")
    return {"removed": len(removed), "deferred": sum(m["result"] == "DEFERRED" for m in manifest), "manifest": manifest}


async def _job_extra(ctx: Ctx, row: ErasureJob) -> dict:
    return {"manifest": row.manifest}


register(Resource(
    path="erasure-jobs", module="gov", model=ErasureJob, title="Erasure jobs", ui="UI-GOV-05", api=20, purpose="Recheck the retention trigger and active holds immediately before deleting eligible personal data.",
    label=lambda r: f"#{str(r.id)[:8]}", search=["outcome", "proof_ref"], states=["DRAFT", "PARTIAL", "EXECUTED"],
    fields=[F("privacy_case_id", "Privacy case", ref="privacy-cases", edit=False), F("scheduled_at", "Planned for", "time"), F("object_refs", "Records", "tags", edit=False, listed=False, help="customers:<id>, name_forms:<id> or letter_snapshots:<id>"),
            F("outcome", "Outcome", required=False, write=False), F("hold_id", "Hold", ref="holds", required=False, write=False), F("proof_ref", "Proof", required=False, write=False, listed=False)],
    before_create=_plan_erasure, extra=_job_extra,
    actions=[Action("execute", "Execute", _execute, states=["DRAFT", "PARTIAL"], api="API-GOV-024", help="By a second person. Checks holds and retention for every record, then erases for good.")]))

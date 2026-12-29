"""M05 Application intake: submission windows, applications, checklists, evidence and frozen revisions (FR-041 to FR-050)."""
import hashlib
import json
from typing import Any, Optional

from sqlalchemy import func, or_, select, update

from app.api.v1.notifications import notify
from app.core.exceptions import conflict, unprocessable
from app.models.base import utc_now
from app.models.geography import Village
from app.models.jurisdiction import CasePolicy
from app.models.licensing import Address, Application, Company, Customer, Evidence, Letter, OperationYear, Requirement, SiteAddress, Store, Submission
from app.resources.applicants import short
from app.resources.geography import path_of
from app.resources.premises import certification, confirmed_address, layouts, valid_check
from app.resources.privacy import CUSTOMER_FIELDS
from app.services import attachments
from app.services.engine import Action, Ctx, F, Resource, knows_applicants, plain, register
from app.services.storage_service import load_object

KINDS = ["NEW", "RENEWAL"]
# M06 and M08 join in here, so that this module does not depend on later ones. Each gets (ctx, case, ...).
BEFORE_SUBMIT: list = []      # may refuse, or give back further content for the revision
AFTER_SUBMIT: list = []       # gets the frozen revision too
AFTER_TAKE_BACK: list = []
MORE_ABOUT_CASE: list = []    # further facts for the detail view
OPEN_FOR_CHANGES = ["DRAFT", "RETURNED"]


# ─── Operation years ───────────────────────────────────────────────────────
def _window(start, end) -> None:
    if end < start:
        raise unprocessable("ERR_VALIDATION_FAILED", "The last day is before the first one", "ថ្ងៃចុងក្រោយនៅមុនថ្ងៃដំបូង", [{"field": "closes_on"}])


async def _year_create(ctx: Ctx, data: dict) -> None:
    if not data.get("jurisdiction_id"):
        raise unprocessable("ERR_VALIDATION_FAILED", "Choose an office", "សូមជ្រើសរើសការិយាល័យ", [{"field": "jurisdiction_id"}])
    _window(data["opens_on"], data["closes_on"])


async def _year_update(ctx: Ctx, row: OperationYear, data: dict) -> None:
    _window(data.get("opens_on") or row.opens_on, data.get("closes_on") or row.closes_on)


async def _open_year(ctx: Ctx, row: OperationYear, p: dict) -> dict:
    """BR-APP-01. One open window per office and year, and no day that belongs to two windows of one year."""
    if not row.jurisdiction_id:
        raise unprocessable("ERR_VALIDATION_FAILED", "Choose an office", "សូមជ្រើសរើសការិយាល័យ", [{"field": "jurisdiction_id"}])
    clash = (await ctx.db.execute(select(OperationYear).where(
        OperationYear.id != row.id, OperationYear.jurisdiction_id == row.jurisdiction_id, OperationYear.year_value == row.year_value,
        or_(OperationYear.state == "OPEN", (OperationYear.state == "CLOSED") & (OperationYear.opens_on <= row.closes_on) & (OperationYear.closes_on >= row.opens_on))))).scalars().first()
    if clash:
        raise conflict("YEAR_WINDOW_OVERLAP", f"There is a window for {row.year_value} already: {clash.opens_on} to {clash.closes_on}.", f"មានរយៈពេលដាក់ពាក្យសម្រាប់ឆ្នាំ {row.year_value} រួចហើយ។",
                       {"opens_on": str(clash.opens_on), "closes_on": str(clash.closes_on), "state": clash.state})
    row.state = "OPEN"
    return {"opens_on": str(row.opens_on), "closes_on": str(row.closes_on)}


async def _close_year(ctx: Ctx, row: OperationYear, p: dict) -> dict:
    row.state, row.closes_on = "CLOSED", max(row.opens_on, min(row.closes_on, ctx.today()))
    return {"closes_on": str(row.closes_on)}


async def _year_extra(ctx: Ctx, row: OperationYear) -> dict:
    states = dict((await ctx.db.execute(select(Application.state, func.count(Application.id)).where(Application.operation_year_id == row.id).group_by(Application.state))).all())
    return {"applications": states, "accepts_applications_today": takes_applications(row, ctx.today())}


def takes_applications(year: OperationYear, today) -> bool:
    return year.state == "OPEN" and year.opens_on <= today <= year.closes_on


register(Resource(
    path="operation-years", module="app", model=OperationYear, title="Operation years", ui="UI-APP-01", api=1, purpose="Reject overlapping submission windows for the same licence year.",
    label=lambda r: r.year_value, search=["year_value"], states=["DRAFT", "OPEN", "CLOSED", "LEGACY"], order="-year_value", duplicate="YEAR_WINDOW_OVERLAP",
    fields=[F("jurisdiction_id", "Office", ref="jurisdictions", required=False), F("year_value", "Licence year", pattern=r"^(19|20)\d\d$", max=4, help="Four digits, such as 2027"), F("opens_on", "Applications from", "day"), F("closes_on", "Applications until", "day")],
    before_create=_year_create, before_update=_year_update, extra=_year_extra,
    actions=[Action("open", "Open", _open_year, states=["DRAFT"], api="API-APP-005", help="From the first to the last day of this window applications can be submitted."),
             Action("close", "Close", _close_year, states=["OPEN"], help="Ends the window today. Submitted applications go on.")]))


# ─── Applications ──────────────────────────────────────────────────────────
async def _store_of_applicant(ctx: Ctx, customer_id, store_id) -> tuple[Store, Company, Customer]:
    """BR-APP-02. The store counts as own when the owner is this person, also under a record that was linked to this one."""
    store, person = await ctx.get(Store, store_id, "store_id"), await ctx.get(Customer, customer_id, "customer_id")
    company = await ctx.get(Company, store.company_id, "store_id")
    owner = await ctx.get(Customer, company.customer_id, "store_id")
    if person.erased_at or person.linked_to_id:
        raise conflict("APPLICANT_CLOSED", "This applicant record is closed. Use the one that goes on.", "កំណត់ត្រាអ្នកស្នើសុំនេះត្រូវបានបិទ។ សូមប្រើកំណត់ត្រាដែលបន្ត។")
    if person.id not in (owner.id, owner.linked_to_id):
        text, km = "This store belongs to another person", "តូបនេះជារបស់បុគ្គលផ្សេង"
        raise unprocessable("STORE_NOT_OWNED", text, km, [{"field": "store_id", "message_en": text, "message_km": km}])
    return store, company, person


async def _application_create(ctx: Ctx, data: dict) -> None:
    await _store_of_applicant(ctx, data["customer_id"], data["store_id"])


async def _application_update(ctx: Ctx, row: Application, data: dict) -> None:
    await _store_of_applicant(ctx, row.customer_id, data.get("store_id") or row.store_id)
    if row.checklist_version and any(n in data and data[n] != getattr(row, n) for n in ("operation_year_id", "request_kind")):
        raise conflict("INVALID_STATE", "Year and kind are fixed with the first submission. Make a new application.", "ឆ្នាំ និងប្រភេទត្រូវបានកំណត់ជាមួយការដាក់លើកដំបូង។ សូមបង្កើតពាក្យស្នើសុំថ្មី។")


async def checklist(ctx: Ctx, year_id, kind: str, version: Optional[int] = None) -> list[Requirement]:
    """The items of one version, or of the version that counts today."""
    stmt = select(Requirement).where(Requirement.operation_year_id == year_id, Requirement.request_kind == kind, Requirement.from_version.is_not(None)).order_by(Requirement.item_code)
    stmt = stmt.where(Requirement.until_version.is_(None)) if version is None else stmt.where(Requirement.from_version <= version, or_(Requirement.until_version.is_(None), Requirement.until_version > version))
    return list((await ctx.db.execute(stmt)).scalars())


async def checklist_version(ctx: Ctx, year_id, kind: str) -> int:
    row = (await ctx.db.execute(select(func.max(Requirement.from_version), func.max(Requirement.until_version)).where(Requirement.operation_year_id == year_id, Requirement.request_kind == kind))).one()
    return max(row[0] or 0, row[1] or 0)


async def positions(ctx: Ctx, case: Application) -> list[dict[str, Any]]:
    """Every checklist position with the file that counts for it. A refused file leaves the position open (FR-047)."""
    files: dict[Any, list[Evidence]] = {}
    for e in (await ctx.db.execute(select(Evidence).where(Evidence.application_id == case.id).order_by(Evidence.created_at))).scalars():
        files.setdefault(e.requirement_id, []).append(e)
    out = []
    for item in await checklist(ctx, case.operation_year_id, case.request_kind, case.checklist_version):
        mine = files.get(item.id, [])
        best = next((e for wanted in ("ACCEPTED", "DRAFT", "REJECTED") for e in reversed(mine) if e.state == wanted), None)
        out.append({"requirement_id": str(item.id), "item_code": item.item_code, "name_en": item.name_en, "name_kh": item.name_kh, "mandatory": item.mandatory,
                    "status": best.state if best else "MISSING", "evidence_id": str(best.id) if best else None, "file_name": best.file_name if best else None,
                    "scan_result": best.scan_result if best else None, "reject_reason": best.reject_reason if best else None})
    return out


async def _content(ctx: Ctx, case: Application, store: Store, company: Company, person: Customer) -> dict[str, Any]:
    """Everything a reviewer decides about, as it was on this day."""
    year = await ctx.get(OperationYear, case.operation_year_id, "operation_year_id")
    homes = {}
    for a in (await ctx.db.execute(select(Address).where(Address.customer_id == person.id, Address.state == "CONFIRMED"))).scalars():
        homes[a.address_kind.lower()] = {"house_no": a.house_no, "street_no": a.street_no, "group_no": a.group_no, "path": await path_of(ctx, await ctx.get(Village, a.village_id, "village_id"))}
    lines: Optional[SiteAddress] = await confirmed_address(ctx, store)
    inspection = await valid_check(ctx, store)
    accepted = (await ctx.db.execute(select(Evidence, Requirement).join(Requirement, Requirement.id == Evidence.requirement_id).where(Evidence.application_id == case.id, Evidence.state == "ACCEPTED").order_by(Requirement.item_code))).all()
    return {
        "request": {"kind": case.request_kind, "licence_year": year.year_value, "checklist_version": case.checklist_version},
        "applicant": {"reference": str(person.id), **{n: plain(getattr(person, n)) for n in CUSTOMER_FIELDS}, "addresses": homes},
        "premises": {"trading_name": company.trading_name, "store": str(store.id), "stall_numbers": layouts(store), "location_version": store.location_version,
                     "path": await path_of(ctx, await ctx.get(Village, store.village_id, "village_id")) if store.village_id else [],
                     "address_line_en": lines.line_en if lines else None, "address_line_kh": lines.line_kh if lines else None,
                     "inspection": {"outcome": inspection.outcome, "checked_on": str(inspection.checked_on)} if inspection else None},
        "evidence": [{"item_code": r.item_code, "digest": e.digest, "file": str(e.id)} for e, r in accepted],
    }


def seal(content: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


async def submit(ctx: Ctx, case: Application, revision: Optional[Submission] = None, note: Optional[str] = None) -> dict[str, Any]:
    """One step for API-APP-010 and API-APP-024: checks the case, freezes the next revision and hands it to the reviewers."""
    if case.state not in OPEN_FOR_CHANGES:
        raise conflict("INVALID_STATE", f"This application is {case.state} already.", "ពាក្យស្នើសុំនេះត្រូវបានដាក់រួចហើយ។", {"state": case.state, "allowed": OPEN_FOR_CHANGES})
    store, company, person = await _store_of_applicant(ctx, case.customer_id, case.store_id)
    year = await ctx.get(OperationYear, case.operation_year_id, "operation_year_id")
    # A correction of a case that came in time may arrive after the last day
    if not takes_applications(year, ctx.today()) and not (case.submitted_at and year.state in ("OPEN", "CLOSED")):
        raise conflict("YEAR_NOT_OPEN", f"No applications for {year.year_value} are accepted today.", f"ថ្ងៃនេះមិនទទួលពាក្យស្នើសុំសម្រាប់ឆ្នាំ {year.year_value} ទេ។", {"state": year.state, "opens_on": str(year.opens_on), "closes_on": str(year.closes_on)})
    await ctx.db.execute(select(Store.id).where(Store.id == store.id).with_for_update())      # two clerks, one store, one year: the second one waits and is refused
    same_year = select(OperationYear.id).where(OperationYear.year_value == year.year_value, OperationYear.jurisdiction_id == year.jurisdiction_id)
    voided = select(Letter.application_id).where(Letter.state == "VOIDED", Letter.application_id.is_not(None))      # a cancelled licence makes room for a new request
    other = (await ctx.db.execute(select(Application).where(Application.id != case.id, Application.store_id == store.id, Application.operation_year_id.in_(same_year), Application.state.not_in(["DRAFT", "REFUSED"]), Application.id.not_in(voided)).limit(1))).scalar_one_or_none()
    if other:
        raise conflict("DUPLICATE_APPLICATION", f"This store has an application for {year.year_value} already.", f"តូបនេះមានពាក្យស្នើសុំសម្រាប់ឆ្នាំ {year.year_value} រួចហើយ។", {"reference": str(other.id), "state": other.state})
    more: dict[str, Any] = {}
    for step in BEFORE_SUBMIT:
        more |= await step(ctx, case) or {}
    if case.checklist_version is None:
        case.checklist_version = await checklist_version(ctx, case.operation_year_id, case.request_kind)
    missing = [p for p in await positions(ctx, case) if p["mandatory"] and p["status"] != "ACCEPTED"]
    if missing:
        raise conflict("EVIDENCE_OUTSTANDING", "Accepted evidence is missing for: " + ", ".join(p["name_en"] for p in missing) + ".", "ខ្វះឯកសារភស្តុតាងសម្រាប់៖ " + ", ".join(p["name_kh"] for p in missing) + "។",
                       {"outstanding": [{"item_code": p["item_code"], "status": p["status"]} for p in missing]})
    if revision is None:
        revision = (await ctx.db.execute(select(Submission).where(Submission.application_id == case.id, Submission.state == "DRAFT"))).scalar_one_or_none()
    if revision is None:
        revision = Submission(application_id=case.id, revision_no=await _next_revision(ctx, case.id), note=note, submitted_by=ctx.me.username)
        ctx.db.add(revision)
    revision.payload = {**await _content(ctx, case, store, company, person), **more}
    revision.digest, revision.submitted_by, revision.state = seal(revision.payload), ctx.me.username, "FROZEN"
    revision.decided_by, revision.decided_at = ctx.me.id, utc_now()
    case.submitted_at, case.state, case.return_reason = case.submitted_at or utc_now(), "SUBMITTED", None
    await ctx.db.flush()
    await notify(ctx.db, title="Application submitted", message=f"{short(case.id)} · {year.year_value} · {revision.revision_no}", href=f"/applications?id={case.id}", role_code="REVIEWER", category="intake")
    for step in AFTER_SUBMIT:
        await step(ctx, case, revision)
    return {"revision_no": revision.revision_no, "submission": str(revision.id), "digest": revision.digest, "advice": await _advice(ctx, person, store)}


async def _advice(ctx: Ctx, person: Customer, store: Store) -> list[str]:
    """What the reviewer will find. It does not stop the submission; the SRS stops these points at the certificate."""
    points = [p["message_en"] for p in await certification(ctx, store)]
    if person.state != "CHECKED":
        points.append("The applicant is not checked yet")
    if store.state != "CHECKED":
        points.append("The store is not checked yet")
    if await valid_check(ctx, store) is None:
        points.append("The present location has no inspection")
    return points


async def _next_revision(ctx: Ctx, application_id) -> int:
    return (await ctx.db.scalar(select(func.max(Submission.revision_no)).where(Submission.application_id == application_id)) or 0) + 1


async def _submit(ctx: Ctx, row: Application, p: dict) -> dict:
    return await submit(ctx, row, note=p.get("note"))


async def _take_back(ctx: Ctx, row: Application, p: dict) -> dict:
    row.state, row.return_reason = "RETURNED", p["reason"]
    for step in AFTER_TAKE_BACK:
        await step(ctx, row)
    return {"frozen_revisions_kept": await _next_revision(ctx, row.id) - 1}


async def _application_extra(ctx: Ctx, row: Application) -> dict:
    revisions = (await ctx.db.execute(select(Submission).where(Submission.application_id == row.id).order_by(Submission.revision_no))).scalars()
    extra: dict[str, Any] = {"checklist": await positions(ctx, row), "has_policy": bool(await ctx.db.scalar(select(func.count(CasePolicy.id)).where(CasePolicy.application_id == row.id))), "revisions": [{"revision_no": s.revision_no, "submitted_by": s.submitted_by, "submitted_at": plain(s.decided_at), "state": s.state} for s in revisions]}
    if row.state in OPEN_FOR_CHANGES:
        extra["to_do"] = await _advice(ctx, await ctx.get(Customer, row.customer_id, "customer_id"), await ctx.get(Store, row.store_id, "store_id"))
    else:
        extra["policy_bound"] = bool(await ctx.db.scalar(select(func.count(CasePolicy.id)).where(CasePolicy.application_id == row.id, CasePolicy.state != "DRAFT")))
    for step in MORE_ABOUT_CASE:
        extra |= await step(ctx, row)
    return extra


def of_application(column):
    return lambda villages: column.in_(select(Application.id).where(Application.store_id.in_(select(Store.id).where(Store.village_id.in_(villages)))))


register(Resource(
    path="applications", module="app", model=Application, title="Applications", ui="UI-APP-02", api=6, purpose="Require an open year and a store belonging to the applicant.",
    label=lambda r: f"{r.request_kind} · {short(r.id)}", search=["request_kind"], editable=OPEN_FOR_CHANGES, states=["DRAFT", "SUBMITTED", "RETURNED", "REVIEWED", "APPROVED", "ISSUED", "REFUSED"],
    find=lambda like: Application.store_id.in_(select(Store.id).where(or_(Store.store_no_en.ilike(like, escape="\\"), Store.store_no_kh.ilike(like, escape="\\"), Store.company_id.in_(select(Company.id).where(Company.trading_name.ilike(like, escape="\\")))))),
    place=lambda villages: Application.store_id.in_(select(Store.id).where(Store.village_id.in_(villages))),
    fields=[F("customer_id", "Applicant", ref="customers", edit=False), F("store_id", "Store", ref="stores"), F("operation_year_id", "Licence year", ref="operation-years"), F("request_kind", "Request", options=KINDS, max=20),
            F("submitted_at", "Submitted", "time", required=False, write=False), F("checklist_version", "Checklist version", "int", required=False, write=False, listed=False), F("return_reason", "Reason of the return", "long", required=False, write=False, listed=False)],
    before_create=_application_create, before_update=_application_update, extra=_application_extra,
    actions=[Action("submit", "Submit", _submit, states=OPEN_FOR_CHANGES, api="API-APP-010", help="Freezes a revision and hands it to the reviewers. Needs an open year, a store of the applicant and all mandatory evidence.", params=[F("note", "Note", "long", required=False, help="After a correction: what was changed")]),
             Action("take-back", "Take back", _take_back, states=["SUBMITTED"], help="For a correction. The frozen revision stays, the next submission makes a new one.", params=[F("reason", "Reason", "long")])]))


# ─── Checklists ────────────────────────────────────────────────────────────
PRIOR_LETTER = "PRIOR_LETTER"


async def _item_create(ctx: Ctx, data: dict) -> None:
    _renewal_only(data["item_code"], data["request_kind"])


async def _item_update(ctx: Ctx, row: Requirement, data: dict) -> None:
    _renewal_only(data.get("item_code") or row.item_code, row.request_kind)


def _renewal_only(code: str, kind: str) -> None:
    if code == PRIOR_LETTER and kind != "RENEWAL":
        raise unprocessable("RENEWAL_ITEM_ONLY", "Only a renewal asks for the prior letter", "មានតែការបន្តប៉ុណ្ណោះដែលត្រូវការលិខិតមុន", [{"field": "item_code"}])


async def _publish_list(ctx: Ctx, row: Requirement, p: dict) -> dict:
    """BR-APP-03. All drafts of one list (year and kind) become its next version together. Items without a draft go on."""
    await ctx.db.execute(select(OperationYear.id).where(OperationYear.id == row.operation_year_id).with_for_update())
    mine = (Requirement.operation_year_id == row.operation_year_id, Requirement.request_kind == row.request_kind)
    drafts = (await ctx.db.execute(select(Requirement).where(*mine, Requirement.state == "DRAFT").order_by(Requirement.item_code))).scalars().all()
    codes = [d.item_code for d in drafts]
    twice = {c for c in codes if codes.count(c) > 1}
    if twice:
        raise conflict("DUPLICATE_ITEM", f"There is more than one draft for {', '.join(sorted(twice))}.", "មានសេចក្តីព្រាងលើសពីមួយសម្រាប់ធាតុដូចគ្នា។")
    present = await checklist(ctx, row.operation_year_id, row.request_kind)
    if row.request_kind == "RENEWAL" and not any(i.item_code == PRIOR_LETTER and i.mandatory for i in [*drafts, *(i for i in present if i.item_code not in codes)]):
        raise unprocessable("PRIOR_LETTER_MISSING", f"A renewal list needs the mandatory item {PRIOR_LETTER}", "បញ្ជីបន្តត្រូវមានលិខិតមុនជាកាតព្វកិច្ច", [{"field": "item_code"}])
    version = await checklist_version(ctx, row.operation_year_id, row.request_kind) + 1
    for old in present:
        if old.item_code in codes:
            old.until_version, old.state = version, "SUPERSEDED"
    for item in drafts:
        item.from_version, item.state = version, "PUBLISHED"
    return {"version": version, "published": codes}


async def _end_item(ctx: Ctx, row: Requirement, p: dict) -> dict:
    if row.item_code == PRIOR_LETTER:
        raise conflict("PRIOR_LETTER_MISSING", "A renewal always asks for the prior letter.", "ការបន្តតែងតែត្រូវការលិខិតមុន។")
    await ctx.db.execute(select(OperationYear.id).where(OperationYear.id == row.operation_year_id).with_for_update())
    row.until_version, row.state = await checklist_version(ctx, row.operation_year_id, row.request_kind) + 1, "SUPERSEDED"
    return {"version": row.until_version}


async def _item_extra(ctx: Ctx, row: Requirement) -> dict:
    return {"checklist_version": await checklist_version(ctx, row.operation_year_id, row.request_kind), "checklist_today": [{"item_code": i.item_code, "name_en": i.name_en, "name_kh": i.name_kh, "mandatory": i.mandatory} for i in await checklist(ctx, row.operation_year_id, row.request_kind)]}


register(Resource(
    path="requirements", module="app", model=Requirement, title="Requirements", ui="UI-APP-03", api=11, purpose="Version separate new and renewal checklists.",
    label=lambda r: f"{r.request_kind} · {r.item_code}", search=["item_code", "name_en", "name_kh"], states=["DRAFT", "PUBLISHED", "SUPERSEDED"], order="item_code",
    fields=[F("operation_year_id", "Licence year", ref="operation-years", edit=False), F("request_kind", "Request", options=KINDS, max=20, edit=False), F("item_code", "Item", pattern=r"^[A-Z][A-Z0-9_]{1,39}$", max=40, help="Capital letters, such as IDENTITY or PRIOR_LETTER"),
            F("name_en", "Name (English)"), F("name_kh", "Name (Khmer)"), F("mandatory", "Mandatory", "bool", required=False, default=True, listed=False), F("from_version", "From version", "int", required=False, write=False), F("until_version", "Until version (not included)", "int", required=False, write=False, listed=False)],
    before_create=_item_create, before_update=_item_update, extra=_item_extra,
    actions=[Action("publish", "Publish", _publish_list, states=["DRAFT"], api="API-APP-015", help="Publishes all drafts of this year and kind together as the next version of the list."),
             Action("end", "Take off the list", _end_item, states=["PUBLISHED"], help="The next version goes without this item. Submitted applications keep their list.")]))


# ─── Evidence ──────────────────────────────────────────────────────────────
async def _no_plain_evidence(ctx: Ctx, data: dict) -> None:
    raise unprocessable("UPLOAD_NEEDED", "Upload the file itself, key and digest are made here: POST /evidence/upload", "សូមផ្ទុកឯកសារផ្ទាល់", [{"field": "digest"}])


async def open_case(ctx: Ctx, application_id) -> Application:
    case = (await ctx.db.execute(select(Application).where(Application.id == application_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    if case.state not in OPEN_FOR_CHANGES:
        raise conflict("REVISION_FROZEN", "This application is submitted. Take it back for a correction first.", "ពាក្យស្នើសុំនេះត្រូវបានដាក់។ សូមយកមកវិញដើម្បីកែជាមុនសិន។", {"state": case.state})
    return case


async def _accept(ctx: Ctx, row: Evidence, p: dict) -> dict:
    """FR-047: a clean file for exactly one position."""
    case = await open_case(ctx, row.application_id)
    if row.scan_result != attachments.CLEAN:
        raise conflict("NOT_SCANNED", "The malware scanner has not cleared this file yet. Try again in a few minutes.", "ឯកសារនេះមិនទាន់ត្រូវបានស្កេនមេរោគទេ។ សូមព្យាយាមម្តងទៀតក្នុងពេលបន្តិចទៀត។")
    data = await load_object(row.object_key, row.storage)
    if data is None or attachments.digest(data) != row.digest:
        raise conflict("FILE_CHANGED", "The stored file is missing or is not the one that was uploaded. Upload it again.", "ឯកសារដែលបានរក្សាទុកបាត់ ឬខុសពីឯកសារដើម។ សូមផ្ទុកម្តងទៀត។")
    if await ctx.db.scalar(select(func.count(Evidence.id)).where(Evidence.application_id == case.id, Evidence.digest == row.digest, Evidence.state == "ACCEPTED", Evidence.requirement_id != row.requirement_id)):
        raise conflict("ATTACHMENT_ALREADY_BOUND", "This file counts for another position of the checklist already.", "ឯកសារនេះត្រូវបានប្រើសម្រាប់ធាតុផ្សេងរួចហើយ។")
    replaced = (await ctx.db.execute(update(Evidence).where(Evidence.application_id == case.id, Evidence.requirement_id == row.requirement_id, Evidence.state == "ACCEPTED", Evidence.id != row.id).values(state="SUPERSEDED"))).rowcount
    row.state, row.reject_reason = "ACCEPTED", None
    return {"replaced": replaced}


async def _reject(ctx: Ctx, row: Evidence, p: dict) -> dict:
    await open_case(ctx, row.application_id)
    row.state, row.reject_reason = "REJECTED", p["reason"]
    return {"position": "MISSING"}


register(Resource(
    path="evidence", module="app", model=Evidence, title="Evidence", ui="UI-APP-04", api=16, purpose="Bind a clean attachment to exactly one checklist position.",
    label=lambda r: r.file_name or short(r.id), search=["file_name", "digest"], patch=True, editable=[], states=["DRAFT", "ACCEPTED", "REJECTED", "SUPERSEDED", "ERASED"], place=of_application(Evidence.application_id),
    fields=[F("application_id", "Application", ref="applications", edit=False), F("requirement_id", "Checklist position", ref="requirements", edit=False), F("file_name", "File", required=False, write=False), F("scan_result", "Malware scan", options=["CLEAN", "INFECTED", "NOT_SCANNED"], write=False),
            F("size_bytes", "Size (bytes)", "int", write=False), F("content_type", "File type", write=False, listed=False), F("object_key", "Storage key", write=False, listed=False), F("digest", "Digest (SHA-256)", write=False, listed=False), F("reject_reason", "Reason of the refusal", "long", required=False, write=False, listed=False)],
    before_create=_no_plain_evidence,
    actions=[Action("accept", "Accept", _accept, states=["DRAFT"], api="API-APP-020", help="Open the file first. It then counts for this position and replaces the one before."),
             Action("reject", "Refuse", _reject, states=["DRAFT", "ACCEPTED"], params=[F("reason", "Reason", "long")], help="The position stays open until another file is accepted.")]))


# ─── Frozen revisions ──────────────────────────────────────────────────────
async def _revision_create(ctx: Ctx, data: dict) -> None:
    case = await open_case(ctx, data["application_id"])
    if await ctx.db.scalar(select(func.count(Submission.id)).where(Submission.application_id == case.id, Submission.state == "DRAFT")):
        raise conflict("REVISION_OPEN", "This application has an open revision already.", "ពាក្យស្នើសុំនេះមានកំណែបើករួចហើយ។")
    data |= {"revision_no": await _next_revision(ctx, case.id), "submitted_by": ctx.me.username}


async def _freeze(ctx: Ctx, row: Submission, p: dict) -> dict:
    return await submit(ctx, await open_case(ctx, row.application_id), row)


async def _revision_extra(ctx: Ctx, row: Submission) -> dict:
    if row.state == "DRAFT":
        return {}
    if not row.payload:
        return {"content": None}
    content = dict(row.payload)
    if not knows_applicants(ctx.me):
        content["applicant"] = {"reference": short(content["applicant"]["reference"])}
    return {"unchanged_since_submission": seal(row.payload) == row.digest, "content": content}


register(Resource(
    path="submissions", module="app", model=Submission, title="Submissions", ui="UI-APP-05", api=21, purpose="Capture the submitted revision and prevent subsequent edits to it.",
    label=lambda r: f"{short(r.application_id)} · {r.revision_no}", search=["submitted_by", "note", "digest"], patch=False, states=["DRAFT", "FROZEN", "ERASED"], place=of_application(Submission.application_id), duplicate="REVISION_OPEN",
    fields=[F("application_id", "Application", ref="applications"), F("revision_no", "Revision", "int", write=False), F("submitted_by", "Submitted by", write=False), F("note", "Note", "long", required=False, listed=False, help="After a correction: what was changed"),
            F("digest", "Digest (SHA-256)", required=False, write=False)],
    before_create=_revision_create, extra=_revision_extra,
    actions=[Action("freeze", "Freeze", _freeze, states=["DRAFT"], api="API-APP-024", help="Submits the application with this revision. From then on nobody can change the revision.")]))

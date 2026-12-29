"""M08 Annual renewal: predecessor, owner and store, year, changed premises, and the change-over (FR-071 to FR-080)."""
from datetime import date
from typing import Any, Optional

from sqlalchemy import func, select

from app.core.exceptions import AppException, conflict, unprocessable
from app.models.base import utc_now
from app.models.licensing import Application, Assignment, Company, Customer, Decision, Eligibility, Finding, Letter, LetterSnapshot, OperationYear, Renewal, RenewalDiff, Store, Submission, Succession, YearLink
from app.resources import intake, letters, review
from app.resources.applicants import short
from app.resources.intake import OPEN_FOR_CHANGES, of_application
from app.resources.letters import LIVE
from app.resources.premises import confirmed_address
from app.services.engine import Action, Ctx, F, Resource, register

# Field -> its name in the imported letters
PREMISES = {"trading_name": "companyname", "store_no_en": "storenoen", "store_no_kh": "storenokh", "description_en": "descriptionen", "description_kh": "descriptionkh"}
OPEN = ["DRAFT", "LINKED", "CHECKED"]


def _of_renewal(column):
    return lambda villages: column.in_(select(Renewal.id).where(of_application(Renewal.application_id)(villages)))


async def _renewal_of(ctx: Ctx, case_id, lock: bool = False) -> Optional[Renewal]:
    stmt = select(Renewal).where(Renewal.application_id == case_id).execution_options(populate_existing=True)
    return (await ctx.db.execute(stmt.with_for_update() if lock else stmt)).scalar_one_or_none()


async def _one(ctx: Ctx, model, renewal_id):
    return (await ctx.db.execute(select(model).where(model.renewal_id == renewal_id))).scalar_one_or_none()


async def _open(ctx: Ctx, renewal_id, states: Optional[list[str]] = None) -> Renewal:
    row = (await ctx.db.execute(select(Renewal).where(Renewal.id == renewal_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    if row.state not in (states or ["LINKED", "CHECKED"]):
        raise conflict("INVALID_STATE", "Link the letter of the year before first." if row.state == "DRAFT" else f"This renewal is {row.state}.", "សូមភ្ជាប់លិខិតនៃឆ្នាំមុនជាមុនសិន។" if row.state == "DRAFT" else "ការបន្តនេះមិនអាចកែប្រែបានទៀតទេ។", {"state": row.state})
    return row


# ─── Renewals ──────────────────────────────────────────────────────────────
async def _renewal_create(ctx: Ctx, data: dict) -> None:
    case = await ctx.get(Application, data["application_id"], "application_id")
    if case.request_kind != "RENEWAL":
        text, km = "This application is not a renewal", "ពាក្យស្នើសុំនេះមិនមែនជាការបន្តទេ"
        raise unprocessable("NOT_A_RENEWAL", text, km, [{"field": "application_id", "message_en": text, "message_km": km}])
    if case.state not in OPEN_FOR_CHANGES:
        raise conflict("INVALID_STATE", f"This application is {case.state} already.", "ពាក្យស្នើសុំនេះត្រូវបានដាក់រួចហើយ។", {"state": case.state})


async def _renewal_update(ctx: Ctx, row: Renewal, data: dict) -> None:
    if "old_letter_no" in data and data["old_letter_no"] != row.old_letter_no:
        await _unlink(ctx, row)


async def _unlink(ctx: Ctx, row: Renewal) -> None:
    """Another predecessor: whatever was checked about the first one is void."""
    for model in (Eligibility, YearLink, RenewalDiff):
        for item in (await ctx.db.execute(select(model).where(model.renewal_id == row.id))).scalars():
            await ctx.db.delete(item)
    row.letter_id, row.state = None, "DRAFT"
    await ctx.db.flush()


async def _describe(ctx: Ctx, letter: Letter) -> dict[str, Any]:
    year = await ctx.db.get(OperationYear, letter.operation_year_id) if letter.operation_year_id else None
    store = await ctx.db.get(Store, letter.store_id) if letter.store_id else None
    company = await ctx.db.get(Company, store.company_id) if store else None
    return {"letter": str(letter.id), "letter_no": letter.letter_no, "civil_date": str(letter.civil_date) if letter.civil_date else None, "licence_year": year.year_value if year else None, "state": letter.state, "store_no": store.store_no_en if store else None, "trading_name": company.trading_name if company else None}


async def _link(ctx: Ctx, row: Renewal, p: dict) -> dict:
    """BR-REN-01: one verified predecessor. Two letters with the same number are never chosen by the program."""
    case = await ctx.get(Application, row.application_id, "application_id")
    found = list((await ctx.db.execute(select(Letter).where(Letter.letter_no == row.old_letter_no.strip(), Letter.state != "PENDING").order_by(Letter.civil_date.desc()))).scalars())
    usable = [x for x in found if x.state in LIVE and x.application_id != case.id]
    chosen = p.get("letter_id")
    if chosen:
        usable = [x for x in usable if x.id == chosen]
        if not usable:
            text, km = "Choose a valid letter with this number", "សូមជ្រើសរើសលិខិតត្រឹមត្រូវដែលមានលេខនេះ"
            raise unprocessable("WRONG_PREDECESSOR", text, km, [{"field": "letter_id", "message_en": text, "message_km": km}])
    if not usable:
        waiting = [x for x in found if x.state == "IMPORTED"]
        if waiting:
            raise conflict("PREDECESSOR_NOT_VERIFIED", "The letter with this number comes from the old database and is not verified yet. Ask an approver to verify it.", "លិខិតដែលមានលេខនេះមកពីមូលដ្ឋានទិន្នន័យចាស់ ហើយមិនទាន់ត្រូវបានផ្ទៀងផ្ទាត់ទេ។", {"candidates": [await _describe(ctx, x) for x in waiting[:20]]})
        text, km = "No valid letter has this number", "មិនមានលិខិតត្រឹមត្រូវដែលមានលេខនេះទេ"
        raise unprocessable("PREDECESSOR_NOT_FOUND", text, km, [{"field": "old_letter_no", "message_en": text, "message_km": km}])
    if len(usable) > 1:
        raise conflict("PREDECESSOR_AMBIGUOUS", f"{len(usable)} letters have this number. Choose the right one.", f"មានលិខិតចំនួន {len(usable)} ដែលមានលេខនេះ។ សូមជ្រើសរើសលិខិតត្រឹមត្រូវ។", {"candidates": [await _describe(ctx, x) for x in usable[:20]]})
    before = usable[0]
    await _unlink(ctx, row)
    row.letter_id, row.state = before.id, "LINKED"
    year = await ctx.db.get(OperationYear, before.operation_year_id) if before.operation_year_id else None
    ctx.db.add_all([Eligibility(renewal_id=row.id, differences=[]), YearLink(renewal_id=row.id, operation_year_id=case.operation_year_id, previous_year=year.year_value if year else "")])
    await ctx.db.flush()
    changed = await _compare(ctx, row, case, before)
    return {"predecessor": await _describe(ctx, before), "chosen_by_hand": bool(chosen), "changed_fields": [c["field_name"] for c in changed]}


async def _to_do(ctx: Ctx, row: Renewal) -> list[str]:
    """What is still missing before the application can be submitted."""
    if row.state == "DRAFT":
        return ["Link the letter of the year before"]
    owner, year = await _one(ctx, Eligibility, row.id), await _one(ctx, YearLink, row.id)
    unseen = await ctx.db.scalar(select(func.count(RenewalDiff.id)).where(RenewalDiff.renewal_id == row.id, RenewalDiff.state == "DRAFT"))
    return [text for missing, text in ((owner is None or owner.state != "CHECKED", "Check owner and store"), (year is None or year.state != "VALIDATED", "Validate the year"), (unseen, "Acknowledge every changed field")) if missing]


async def _progress(ctx: Ctx, row: Renewal) -> None:
    """linked -> checked, once owner, store and year are looked at."""
    await ctx.db.flush()
    owner, year = await _one(ctx, Eligibility, row.id), await _one(ctx, YearLink, row.id)
    if row.state in ("LINKED", "CHECKED"):
        row.state = "CHECKED" if owner and owner.state == "CHECKED" and year and year.state == "VALIDATED" else "LINKED"


async def _renewal_extra(ctx: Ctx, row: Renewal) -> dict:
    if row.letter_id is None:
        return {"to_do": await _to_do(ctx, row)}
    owner, year = await _one(ctx, Eligibility, row.id), await _one(ctx, YearLink, row.id)
    diffs = (await ctx.db.execute(select(RenewalDiff).where(RenewalDiff.renewal_id == row.id).order_by(RenewalDiff.field_name))).scalars()
    out: dict[str, Any] = {"predecessor": await _describe(ctx, await ctx.get(Letter, row.letter_id, "letter_id")),
                           "eligibility": {"state": owner.state, "result": owner.result, "differences": owner.differences} if owner else None,
                           "year": {"state": year.state, "previous_year": year.previous_year} if year else None,
                           "changes": [{"field_name": d.field_name, "prior_value": d.prior_value, "proposed_value": d.proposed_value, "state": d.state} for d in diffs]}
    if row.state in OPEN:
        out["to_do"] = await _to_do(ctx, row)
    return out


register(Resource(
    path="renewals", module="ren", model=Renewal, title="Renewals", ui="UI-REN-01", api=1, purpose="Resolve the prior number to a single verified predecessor.",
    label=lambda r: f"{r.old_letter_no} · {short(r.id)}", search=["old_letter_no"], editable=OPEN, states=["DRAFT", "LINKED", "CHECKED", "SUBMITTED", "COMPLETED", "REFUSED"], duplicate="DUPLICATE_RENEWAL", place=of_application(Renewal.application_id),
    fields=[F("application_id", "Application", ref="applications", edit=False), F("old_letter_no", "Letter no. of the year before", max=60, help="Exactly as on the old letter"), F("letter_id", "Predecessor", ref="letters", required=False, write=False)],
    before_create=_renewal_create, before_update=_renewal_update, extra=_renewal_extra,
    actions=[Action("link", "Find the old letter", _link, states=OPEN, api="API-REN-005", help="Looks for the one valid letter with this number and compares the premises.",
                    params=[F("letter_id", "Predecessor", ref="letters", required=False, help="Only when several letters have this number")])]))


# ─── Eligibility ───────────────────────────────────────────────────────────
async def _needs_link(ctx: Ctx, data: dict) -> None:
    await _open(ctx, data["renewal_id"])


async def _check(ctx: Ctx, row: Eligibility, p: dict) -> dict:
    """BR-REN-02: another owner or store does not stop the renewal, but the reviewer has to clear it."""
    renewal = await _open(ctx, row.renewal_id)
    case, before = await ctx.get(Application, renewal.application_id, "application_id"), await ctx.get(Letter, renewal.letter_id, "letter_id")
    owner = await ctx.db.get(Customer, before.customer_id) if before.customer_id else None
    different = []
    if owner is None or case.customer_id not in (owner.id, owner.linked_to_id):
        different.append("OWNER")
    if before.store_id != case.store_id:
        different.append("STORE")
    row.differences, row.result, row.checked_at, row.state = different, "REVIEW" if different else "ELIGIBLE", utc_now(), "CHECKED"
    await _progress(ctx, renewal)
    return {"result": row.result, "differences": different}


RENEWAL = F("renewal_id", "Renewal", ref="renewals", edit=False)
register(Resource(
    path="eligibility", module="ren", model=Eligibility, title="Eligibility", ui="UI-REN-02", api=6, purpose="Compare predecessor owner and store before renewal.",
    label=lambda r: f"{r.result or 'OPEN'} · {short(r.id)}", search=["result"], editable=[], states=["DRAFT", "CHECKED"], duplicate="DUPLICATE_ELIGIBILITY", place=_of_renewal(Eligibility.renewal_id),
    fields=[RENEWAL, F("result", "Result", options=["ELIGIBLE", "REVIEW"], required=False, write=False), F("differences", "Differences", "tags", required=False, write=False), F("checked_at", "Checked", "time", required=False, write=False)],
    before_create=_needs_link,
    actions=[Action("check", "Check owner and store", _check, states=["DRAFT", "CHECKED"], api="API-REN-010", help="Another owner or store sends the case to the reviewer with a finding.")]))


# ─── Year links ────────────────────────────────────────────────────────────
async def _year_create(ctx: Ctx, data: dict) -> None:
    renewal = await _open(ctx, data["renewal_id"])
    case, before = await ctx.get(Application, renewal.application_id, "application_id"), await ctx.get(Letter, renewal.letter_id, "letter_id")
    year = await ctx.db.get(OperationYear, before.operation_year_id) if before.operation_year_id else None
    data |= {"operation_year_id": case.operation_year_id, "previous_year": year.year_value if year else ""}


def _number(value: str) -> Optional[int]:
    return int(value) if len(value) == 4 and value.isascii() and value.isdigit() else None


async def _validate(ctx: Ctx, row: YearLink, p: dict) -> dict:
    """BR-REN-03."""
    renewal = await _open(ctx, row.renewal_id)
    case = await ctx.get(Application, renewal.application_id, "application_id")
    row.operation_year_id = case.operation_year_id
    target = (await ctx.get(OperationYear, case.operation_year_id, "operation_year_id")).year_value
    old, new = _number(row.previous_year), _number(target)
    if old is None or new is None or new <= old:
        text, km = f"{target} does not follow {row.previous_year or '?'}", f"ឆ្នាំ {target} មិនបន្តពីឆ្នាំ {row.previous_year or '?'} ទេ"
        raise unprocessable("YEAR_NOT_LATER", text, km, [{"field": "operation_year_id", "message_en": text, "message_km": km}])
    row.state = "VALIDATED"
    await _progress(ctx, renewal)
    return {"previous_year": row.previous_year, "target_year": target, "years_without_licence": new - old - 1}


register(Resource(
    path="year-links", module="ren", model=YearLink, title="Year links", ui="UI-REN-03", api=11, purpose="Require the target year to follow the predecessor year chronologically.",
    label=lambda r: f"{r.previous_year} · {short(r.id)}", search=["previous_year"], editable=[], states=["DRAFT", "VALIDATED"], duplicate="DUPLICATE_YEAR_LINK", place=_of_renewal(YearLink.renewal_id),
    fields=[RENEWAL, F("previous_year", "Year of the old letter", required=False, write=False), F("operation_year_id", "New licence year", ref="operation-years", required=False, write=False)],
    before_create=_year_create,
    actions=[Action("validate", "Validate", _validate, states=["DRAFT", "VALIDATED"], api="API-REN-015", help="The new year must be later than the year of the old letter.")]))


# ─── Changed premises ──────────────────────────────────────────────────────
async def _both_sides(ctx: Ctx, case: Application, before: Letter) -> dict[str, tuple[str, str]]:
    """Old letter and new application, field by field. Every character counts, also two spaces."""
    sealed = (await ctx.db.execute(select(LetterSnapshot).where(LetterSnapshot.letter_id == before.id, LetterSnapshot.state != "DRAFT").order_by(LetterSnapshot.created_at.desc()).limit(1))).scalar_one_or_none()
    old = (sealed.payload_json if sealed else None) or {}
    premises, numbers = old.get("premises") or {}, (old.get("premises") or {}).get("stall_numbers") or {}
    prior: dict[str, Any] = {name: old.get(source) for name, source in PREMISES.items()}
    if premises:
        prior = {"trading_name": premises.get("trading_name"), "store_no_en": numbers.get("en"), "store_no_kh": numbers.get("km"), "description_en": old.get("description_en"), "description_kh": old.get("description_kh")}
    prior["description_en"], prior["description_kh"] = prior["description_en"] or before.description_en, prior["description_kh"] or before.description_kh
    if not any(prior.values()) and before.store_id:       # contents removed: the store of the old letter is all that is left
        was = await ctx.get(Store, before.store_id, "store_id")
        prior |= {"trading_name": (await ctx.get(Company, was.company_id, "store_id")).trading_name, "store_no_en": was.store_no_en, "store_no_kh": was.store_no_kh}
    store = await ctx.get(Store, case.store_id, "store_id")
    company, lines = await ctx.get(Company, store.company_id, "store_id"), await confirmed_address(ctx, store)
    proposed = {"trading_name": company.trading_name, "store_no_en": store.store_no_en, "store_no_kh": store.store_no_kh, "description_en": lines.line_en if lines else None, "description_kh": lines.line_kh if lines else None}
    return {name: (prior[name] or "", proposed[name] or "") for name in PREMISES}


async def _compare(ctx: Ctx, row: Renewal, case: Application, before: Letter) -> list[dict[str, str]]:
    """Brings the list of differences up to date. A difference that somebody has seen stays acknowledged while it is the same."""
    known = {d.field_name: d for d in (await ctx.db.execute(select(RenewalDiff).where(RenewalDiff.renewal_id == row.id))).scalars()}
    changed = []
    for name, (old, new) in (await _both_sides(ctx, case, before)).items():
        item = known.get(name)
        if old == new:
            if item:
                await ctx.db.delete(item)
            continue
        changed.append({"field_name": name, "prior_value": old, "proposed_value": new})
        if item is None:
            ctx.db.add(RenewalDiff(renewal_id=row.id, field_name=name, prior_value=old, proposed_value=new))
        elif (item.prior_value, item.proposed_value) != (old, new):
            item.prior_value, item.proposed_value, item.state = old, new, "DRAFT"
    await ctx.db.flush()
    return changed


async def _diff_create(ctx: Ctx, data: dict) -> None:
    renewal = await _open(ctx, data["renewal_id"])
    old, new = (await _both_sides(ctx, await ctx.get(Application, renewal.application_id, "application_id"), await ctx.get(Letter, renewal.letter_id, "letter_id")))[data["field_name"]]
    if old == new:
        raise conflict("NO_DIFFERENCE", "This field did not change.", "ព័ត៌មាននេះមិនបានផ្លាស់ប្តូរទេ។")
    data |= {"prior_value": old, "proposed_value": new}


async def _acknowledge(ctx: Ctx, row: RenewalDiff, p: dict) -> dict:
    renewal = await _open(ctx, row.renewal_id)
    old, new = (await _both_sides(ctx, await ctx.get(Application, renewal.application_id, "application_id"), await ctx.get(Letter, renewal.letter_id, "letter_id")))[row.field_name]
    if (old, new) != (row.prior_value, row.proposed_value):
        row.prior_value, row.proposed_value = old, new
        await ctx.fail_after_saving(conflict("DIFFERENCE_CHANGED", "The premises changed in the meantime. Compare the values once more.", "ទីតាំងបានផ្លាស់ប្តូរក្នុងពេលនេះ។ សូមប្រៀបធៀបម្តងទៀត។", {"prior_value": old, "proposed_value": new}))
    row.state = "ACKNOWLEDGED"
    return {"field_name": row.field_name}


register(Resource(
    path="renewal-diffs", module="ren", model=RenewalDiff, title="Renewal differences", ui="UI-REN-04", api=16, purpose="Highlight every changed bilingual premises field before submission.",
    label=lambda r: f"{r.field_name.upper()} · {short(r.id)}", search=["field_name", "prior_value", "proposed_value"], editable=[], states=["DRAFT", "ACKNOWLEDGED"], duplicate="DUPLICATE_DIFFERENCE", place=_of_renewal(RenewalDiff.renewal_id),
    fields=[RENEWAL, F("field_name", "Field", options=list(PREMISES), max=40), F("prior_value", "On the old letter", "long", required=False, write=False), F("proposed_value", "In the application", "long", required=False, write=False)],
    before_create=_diff_create,
    actions=[Action("acknowledge", "Acknowledge", _acknowledge, states=["DRAFT"], api="API-REN-020", help="The applicant has confirmed that this change is meant.")]))


# ─── Successions ───────────────────────────────────────────────────────────
async def _successor(ctx: Ctx, renewal: Renewal) -> Letter:
    letter = (await ctx.db.execute(select(Letter).where(Letter.application_id == renewal.application_id, Letter.state == "ISSUED"))).scalar_one_or_none()
    if letter is None:
        raise conflict("SUCCESSOR_NOT_ISSUED", "The new letter is not issued yet. The old licence stays as it is.", "លិខិតថ្មីមិនទាន់ត្រូវបានចេញទេ។ អាជ្ញាបណ្ណចាស់នៅដដែល។")
    return letter


async def _starts(ctx: Ctx, letter: Letter) -> date:
    """The old licence covers its year to the end, also when the new letter is issued earlier."""
    year = _number((await ctx.get(OperationYear, letter.operation_year_id, "operation_year_id")).year_value)
    return max(letter.civil_date, date(year, 1, 1)) if year else letter.civil_date


async def _succession_create(ctx: Ctx, data: dict) -> None:
    letter = await _successor(ctx, await _open(ctx, data["renewal_id"], ["SUBMITTED"]))
    data |= {"letter_id": letter.id, "effective_on": await _starts(ctx, letter)}


async def _complete(ctx: Ctx, row: Succession, p: dict) -> dict:
    """FR-079: only now, with a valid new letter and its first day reached, the old one is superseded."""
    renewal = await _open(ctx, row.renewal_id, ["SUBMITTED"])
    letter = await _successor(ctx, renewal)
    row.letter_id = letter.id
    if row.effective_on > ctx.today():
        raise conflict("NOT_YET_EFFECTIVE", f"The new licence starts on {row.effective_on}. Until then the old one counts.", f"អាជ្ញាបណ្ណថ្មីចាប់ផ្តើមនៅថ្ងៃ {row.effective_on}។", {"effective_on": str(row.effective_on)})
    before = (await ctx.db.execute(select(Letter).where(Letter.id == renewal.letter_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    if before.state == "ISSUED":           # a verified letter of the old database keeps its state (SRS 16.3)
        before.state = "SUPERSEDED"
    renewal.state, row.state = "COMPLETED", "COMPLETED"
    return {"old_letter": before.letter_no, "old_state": before.state, "new_letter": letter.letter_no}


register(Resource(
    path="successions", module="ren", model=Succession, title="Successions", ui="UI-REN-05", api=21, purpose="Preserve prior coverage until the successor is issued.",
    label=lambda r: f"{r.effective_on} · {short(r.id)}", search=["effective_on"], editable=[], states=["DRAFT", "COMPLETED"], order="effective_on", duplicate="DUPLICATE_SUCCESSION", place=_of_renewal(Succession.renewal_id),
    fields=[RENEWAL, F("letter_id", "New letter", ref="letters", required=False, write=False), F("effective_on", "Valid from", "day", required=False, write=False)],
    before_create=_succession_create,
    actions=[Action("complete", "Complete", _complete, states=["DRAFT"], api="API-REN-025", help="From the first day of the new licence the old letter counts as superseded.")]))


# ─── Joining in with intake, review and letters ────────────────────────────
def _not_ready(points: list[str]) -> AppException:
    return conflict("RENEWAL_NOT_READY", "The renewal is not ready: " + "; ".join(points) + ".", "ការបន្តមិនទាន់រួចរាល់ទេ។ សូមពិនិត្យជំហានដែលនៅសល់។", {"to_do": points})


async def _before_submit(ctx: Ctx, case: Application) -> dict[str, Any]:
    if case.request_kind != "RENEWAL":
        return {}
    row = await _renewal_of(ctx, case.id, lock=True)
    if row is None:
        raise _not_ready(["Make the renewal record with the old letter number"])
    if row.state in ("LINKED", "CHECKED"):
        before = await ctx.get(Letter, row.letter_id, "letter_id")
        if before.state not in LIVE:
            raise conflict("PREDECESSOR_NOT_VALID", f"The old letter is {before.state} now. Link the right one.", "លិខិតចាស់លែងមានសុពលភាព។ សូមភ្ជាប់លិខិតត្រឹមត្រូវ។", {"state": before.state})
        owner, year = await _one(ctx, Eligibility, row.id), await _one(ctx, YearLink, row.id)
        # Applicant and store may have been changed after the check
        if owner and owner.state == "CHECKED":
            await _check(ctx, owner, {})
        if year and year.state == "VALIDATED":
            await _validate(ctx, year, {})
        await _compare(ctx, row, case, before)
    points = await _to_do(ctx, row)
    if points:
        await ctx.fail_after_saving(_not_ready(points))
    changes = (await ctx.db.execute(select(RenewalDiff).where(RenewalDiff.renewal_id == row.id).order_by(RenewalDiff.field_name))).scalars()
    result = await _one(ctx, Eligibility, row.id)
    row.state = "SUBMITTED"
    return {"renewal": {"old_letter_no": row.old_letter_no, "predecessor": str(row.letter_id), "result": result.result, "differences": result.differences,
                        "changes": [{"field_name": d.field_name, "prior_value": d.prior_value, "proposed_value": d.proposed_value} for d in changes]}}


async def _taken_back(ctx: Ctx, case: Application) -> None:
    row = await _renewal_of(ctx, case.id, lock=True)
    if row and row.state == "SUBMITTED":
        row.state = "CHECKED"


async def _claimed(ctx: Ctx, assignment: Assignment, case: Application) -> None:
    """AC-073: another owner or store reaches the reviewer as a mandatory finding, once per case."""
    row = await _renewal_of(ctx, case.id)
    result = await _one(ctx, Eligibility, row.id) if row else None
    different = result.differences if result and result.result == "REVIEW" else []
    if row is None and case.request_kind == "RENEWAL":      # submitted before this program knew renewals
        different = ["PREDECESSOR"]
    for kind in different:
        known = await ctx.db.scalar(select(func.count(Finding.id)).join(Assignment, Assignment.id == Finding.assignment_id).join(Submission, Submission.id == Assignment.submission_id)
                                    .where(Submission.application_id == case.id, Finding.item_code == f"{kind}_CHANGED"))
        if not known:
            ctx.db.add(Finding(assignment_id=assignment.id, item_code=f"{kind}_CHANGED", severity="MANDATORY", state="RAISED", note={"OWNER": "The old letter belongs to another owner", "STORE": "The old letter belongs to another store", "PREDECESSOR": "The old letter is not linked. Return the case to intake"}[kind]))
    await ctx.db.flush()


async def _decided(ctx: Ctx, decision: Decision, case: Application, revision: Submission) -> dict[str, Any]:
    """AC-079: a refusal ends the renewal and touches nothing else."""
    row = await _renewal_of(ctx, case.id, lock=True)
    if row and decision.outcome == "REFUSED":
        row.state = "REFUSED"
    return {}


async def _letter_issued(ctx: Ctx, letter: Letter, case: Application) -> dict[str, Any]:
    row = await _renewal_of(ctx, case.id, lock=True)
    if row is None or row.state != "SUBMITTED" or await _one(ctx, Succession, row.id):
        return {}
    starts = await _starts(ctx, letter)
    ctx.db.add(Succession(renewal_id=row.id, letter_id=letter.id, effective_on=starts))
    await ctx.db.flush()
    return {"old_letter": row.old_letter_no, "effective_on": str(starts)}


async def _letter_replaced(ctx: Ctx, original: Letter, successor: Letter) -> None:
    for item in (await ctx.db.execute(select(Succession).where(Succession.letter_id == original.id))).scalars():
        item.letter_id = successor.id


async def _about_case(ctx: Ctx, case: Application) -> dict[str, Any]:
    row = await _renewal_of(ctx, case.id)
    if row is None:
        return {"renewal_to_do": ["Make the renewal record with the old letter number"]} if case.request_kind == "RENEWAL" and case.state in OPEN_FOR_CHANGES else {}
    return {"renewal": {"old_letter_no": row.old_letter_no, "state": row.state}, **({"renewal_to_do": points} if row.state in OPEN and (points := await _to_do(ctx, row)) else {})}


intake.BEFORE_SUBMIT.append(_before_submit)
intake.AFTER_TAKE_BACK.append(_taken_back)
intake.MORE_ABOUT_CASE.append(_about_case)
review.AFTER_CLAIM.append(_claimed)
review.AFTER_DECISION.append(_decided)
letters.AFTER_ISSUE.append(_letter_issued)
letters.AFTER_REPLACEMENT.append(_letter_replaced)

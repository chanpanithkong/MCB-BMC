"""M07 Licence letters: number series, issue once per decision, sealed contents, voids and replacements (FR-061 to FR-070)."""
import re
from datetime import date
from typing import Any, Optional

from sqlalchemy import func, or_, select

from app.core.exceptions import conflict, unprocessable
from app.models.auth import User
from app.models.base import as_utc, utc_now
from app.models.geography import Village
from app.models.jurisdiction import CasePolicy
from app.models.languages import FormatProfile
from app.models.licensing import Application, Company, Customer, Decision, Letter, LetterSnapshot, NumberSeries, OperationYear, Replacement, Store, Submission, Void
from app.resources import review
from app.resources.applicants import short
from app.resources.geography import path_of
from app.resources.intake import seal
from app.resources.jurisdiction import recheck_case
from app.resources.premises import certification, confirmed_address, layouts, of_store
from app.services.common import emit_event
from app.services.engine import Action, Ctx, F, Resource, knows_applicants, register
from app.services.policy import format_civil
from app.services.writer import assert_writer, reserve_number

LIVE = ["ISSUED", "VERIFIED"]          # letters that stand for a licence
# How a date is written when the office has no tested format profile for the language
USUAL = {"en": FormatProfile(language_tag="en", calendar_code="gregorian", date_pattern="d MMMM yyyy", numbering_system="latn"),
         "km": FormatProfile(language_tag="km", calendar_code="gregorian", date_pattern="ថ្ងៃទី dd ខែ MMMM ឆ្នាំ yyyy", numbering_system="khmr")}
AFTER_ISSUE: list = []                 # M08 prepares the succession
MORE_ABOUT_LETTER: list = []           # M09 adds what was printed


def of_letter(column):
    return lambda villages: column.in_(select(Letter.id).where(of_store(Letter.store_id)(villages)))


# ─── Number series ─────────────────────────────────────────────────────────
async def _series_create(ctx: Ctx, data: dict) -> None:
    year = await ctx.get(OperationYear, data["operation_year_id"], "operation_year_id")
    data["jurisdiction_id"] = year.jurisdiction_id
    data["prefix"] = data.get("prefix") or ""
    data["last_value"] = data.get("last_value") or 0


async def _series_update(ctx: Ctx, row: NumberSeries, data: dict) -> None:
    if "prefix" in data:
        data["prefix"] = data["prefix"] or ""
    if "last_value" in data and data["last_value"] is None:
        data["last_value"] = 0


def _same_year(year: OperationYear):
    """All windows of one licence year of one office share their numbers."""
    return select(OperationYear.id).where(OperationYear.year_value == year.year_value, or_(OperationYear.jurisdiction_id == year.jurisdiction_id, OperationYear.jurisdiction_id.is_(None)))


async def _highest_used(ctx: Ctx, year: OperationYear, prefix: str) -> int:
    """Also counts the imported letters, so that a new series never repeats a number of the old register."""
    numbers = (await ctx.db.execute(select(Letter.letter_no).where(Letter.operation_year_id.in_(_same_year(year)), Letter.letter_no.startswith(prefix, autoescape=True)))).scalars()
    return max((int(m[1]) for n in numbers if (m := re.fullmatch(r"(\d{1,9})", n[len(prefix):], re.ASCII))), default=0)


async def _open_series(ctx: Ctx, row: NumberSeries, p: dict) -> dict:
    year = (await ctx.db.execute(select(OperationYear).where(OperationYear.id == row.operation_year_id).with_for_update())).scalar_one()
    if await ctx.db.scalar(select(func.count(NumberSeries.id)).where(NumberSeries.id != row.id, NumberSeries.operation_year_id.in_(_same_year(year)), NumberSeries.state == "OPEN")):
        raise conflict("SERIES_OPEN", f"There is an open series for {year.year_value} already.", f"មានស៊េរីលេខបើករួចហើយសម្រាប់ឆ្នាំ {year.year_value}។")
    used = await _highest_used(ctx, year, row.prefix)
    if used > row.last_value:
        raise conflict("SERIES_BEHIND", f"Number {row.prefix}{used} is in use already. Set the last number to {used} or more.", f"លេខ {row.prefix}{used} ត្រូវបានប្រើរួចហើយ។", {"highest_used": used})
    row.state = "OPEN"
    return {"next_number": f"{row.prefix}{row.last_value + 1}"}


async def _close_series(ctx: Ctx, row: NumberSeries, p: dict) -> dict:
    row.state = "CLOSED"
    return {"last_value": row.last_value}


async def _reserve(ctx: Ctx, row: NumberSeries, p: dict) -> dict:
    """BR-LIC-01. For a number that is used outside this system; `issue` takes its numbers in the same way by itself."""
    value = await reserve_number(ctx.db, row.id)
    number = f"{row.prefix}{value}"
    return {"number": number, "reason": p["reason"]}


async def _series_extra(ctx: Ctx, row: NumberSeries) -> dict:
    states = dict((await ctx.db.execute(select(Letter.state, func.count(Letter.id)).where(Letter.series_id == row.id).group_by(Letter.state))).all())
    return {"next_number": f"{row.prefix}{row.last_value + 1}", "letters": states}


register(Resource(
    path="number-series", module="lic", model=NumberSeries, title="Number series", ui="UI-LIC-01", api=1, purpose="Allocate numbers atomically within the approved series.",
    label=lambda r: f"{r.prefix}{r.last_value}", search=["prefix"], states=["DRAFT", "OPEN", "CLOSED"], duplicate="DUPLICATE_SERIES",
    fields=[F("operation_year_id", "Licence year", ref="operation-years", edit=False), F("prefix", "Prefix", required=False, max=30, help="Stands before every number, for example KH-. May stay empty"),
            F("last_value", "Last number given out", "int", required=False, default=0, help="0 for a new series, or the last number of the paper register"), F("jurisdiction_id", "Office", ref="jurisdictions", required=False, write=False, listed=False)],
    before_create=_series_create, before_update=_series_update, extra=_series_extra,
    actions=[Action("open", "Approve and open", _open_series, letter="A", states=["DRAFT"], help="From now on letters of this year take their numbers here."),
             Action("reserve", "Reserve a number", _reserve, states=["OPEN"], api="API-LIC-005", counter=True, params=[F("reason", "Reason", "long")], help="Only for a number that is used outside this system. It is never given out again."),
             Action("close", "Close", _close_series, states=["OPEN"], help="No more letters from this series.")]))


# ─── What a letter says ────────────────────────────────────────────────────
async def _dates(ctx: Ctx, office_id, day: date) -> dict[str, str]:
    """FR-135: from the civil date alone. A tested format profile of the office wins over the usual form."""
    out = {}
    for tag, usual in USUAL.items():
        own = (await ctx.db.execute(select(FormatProfile).where(FormatProfile.jurisdiction_id == office_id, FormatProfile.language_tag == tag, FormatProfile.state == "PREVIEWED").order_by(FormatProfile.updated_at.desc()).limit(1))).scalar_one_or_none() if office_id else None
        out[tag] = format_civil(day, own or usual)
    return out


def _full_name(person: dict[str, Any], tag: str) -> str:
    return " ".join(filter(None, [person.get(f"family_{tag}"), person.get(f"given_{tag}")]))


async def _premises_now(ctx: Ctx, store: Store) -> dict[str, Any]:
    company, lines = await ctx.get(Company, store.company_id, "store_id"), await confirmed_address(ctx, store)
    return {"trading_name": company.trading_name, "store": str(store.id), "stall_numbers": layouts(store), "location_version": store.location_version,
            "path": await path_of(ctx, await ctx.get(Village, store.village_id, "village_id")) if store.village_id else [],
            "address_line_en": lines.line_en if lines else None, "address_line_kh": lines.line_kh if lines else None}


async def _approved(ctx: Ctx, letter: Letter) -> Submission:
    """The revision that the decision of this letter is about."""
    decision = await ctx.get(Decision, letter.decision_id, "decision_id")
    recommendation = await ctx.get(review.Recommendation, decision.recommendation_id, "decision_id")
    assignment = await ctx.get(review.Assignment, recommendation.assignment_id, "decision_id")
    return await ctx.get(Submission, assignment.submission_id, "decision_id")


async def _facts(ctx: Ctx, letter: Letter) -> dict[str, Any]:
    """Applicant and premises for the certificate: what was approved. A replacement takes the corrected records of today."""
    store = await ctx.get(Store, letter.store_id, "store_id")
    if letter.state == "PENDING" and letter.decision_id and not await ctx.db.scalar(select(func.count(Replacement.id)).where(Replacement.successor_ref == letter.id)):
        content = (await _approved(ctx, letter)).payload
        person, premises = dict(content.get("applicant") or {}), dict(content.get("premises") or {})
        now = await confirmed_address(ctx, store)
        if now and store.location_version == premises.get("location_version"):       # the address may be confirmed after the submission
            premises["address_line_en"], premises["address_line_kh"] = premises.get("address_line_en") or now.line_en, premises.get("address_line_kh") or now.line_kh
        return {"applicant": person, "premises": {k: v for k, v in premises.items() if k != "inspection"}}
    owner = await ctx.get(Customer, letter.customer_id, "customer_id")
    return {"applicant": {"reference": str(owner.id), **{n: getattr(owner, n) for n in ("family_kh", "given_kh", "family_en", "given_en")}}, "premises": await _premises_now(ctx, store)}


async def content_of(ctx: Ctx, letter: Letter, facts: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Everything that is printed, in one piece (BR-LIC-03)."""
    facts = facts or await _facts(ctx, letter)
    year = await ctx.get(OperationYear, letter.operation_year_id, "operation_year_id")
    person = facts["applicant"]
    return {"letter_no": letter.letter_no, "licence_year": year.year_value, "civil_date": str(letter.civil_date) if letter.civil_date else None, "date_en": letter.date_en, "date_kh": letter.date_kh,
            "office": {"code": ctx.tenant.office_code, "name": ctx.tenant.office_name}, "applicant": {"reference": person.get("reference"), "name_en": _full_name(person, "en"), "name_kh": _full_name(person, "kh")},
            "premises": facts["premises"], "description_en": letter.description_en, "description_kh": letter.description_kh}


async def _series_for(ctx: Ctx, letter: Letter) -> NumberSeries:
    year = await ctx.get(OperationYear, letter.operation_year_id, "operation_year_id")
    series = (await ctx.db.execute(select(NumberSeries).where(NumberSeries.operation_year_id.in_(_same_year(year)), NumberSeries.state == "OPEN").limit(1))).scalar_one_or_none()
    if series is None:
        raise conflict("NO_SERIES", f"There is no open number series for {year.year_value}.", f"មិនមានស៊េរីលេខបើកសម្រាប់ឆ្នាំ {year.year_value} ទេ។")
    return series


async def _give_number(ctx: Ctx, letter: Letter, facts: dict[str, Any], policy: Optional[CasePolicy]) -> LetterSnapshot:
    """Number, dates and seal in one transaction: when any part fails, no number is used."""
    missing = [n for n in ("description_en", "description_kh") if not (getattr(letter, n) or "").strip()]
    if missing:
        text, km = "Both descriptions are needed", "ត្រូវការសេចក្តីពិពណ៌នាជាភាសាទាំងពីរ"
        raise unprocessable("DESCRIPTION_MISSING", text, km, [{"field": n, "message_en": text, "message_km": km} for n in missing])
    if not (_full_name(facts["applicant"], "en") and _full_name(facts["applicant"], "kh")):
        raise conflict("NAME_MISSING", "The applicant needs a name in Khmer and in English.", "អ្នកស្នើសុំត្រូវមានឈ្មោះជាភាសាខ្មែរ និងអង់គ្លេស។")
    series = await _series_for(ctx, letter)
    value = await reserve_number(ctx.db, series.id)
    letter.series_id, letter.letter_no = series.id, f"{series.prefix}{value}"
    letter.issued_at, letter.civil_date = utc_now(), ctx.today()
    dates = await _dates(ctx, series.jurisdiction_id, letter.civil_date)
    letter.date_en, letter.date_kh, letter.state = dates["en"], dates["km"], "ISSUED"
    await ctx.db.flush()
    snapshot = (await ctx.db.execute(select(LetterSnapshot).where(LetterSnapshot.letter_id == letter.id, LetterSnapshot.state == "DRAFT"))).scalars().first() or LetterSnapshot(letter_id=letter.id, digest="")
    snapshot.payload_json = await content_of(ctx, letter, facts)
    snapshot.digest, snapshot.state, snapshot.case_policy_id = seal(snapshot.payload_json), "SEALED", policy.id if policy else None
    snapshot.decided_by, snapshot.decided_at = ctx.me.id, utc_now()
    ctx.db.add(snapshot)
    await ctx.db.flush()
    return snapshot


async def _policy_of(ctx: Ctx, letter: Letter) -> Optional[CasePolicy]:
    return (await ctx.db.execute(select(CasePolicy).where(CasePolicy.application_id == letter.application_id))).scalar_one_or_none() if letter.application_id else None


# ─── Letters ───────────────────────────────────────────────────────────────
async def _new_letter(ctx: Ctx, decision: Decision, case: Application, revision: Submission) -> dict[str, Any]:
    premises = revision.payload.get("premises") or {}
    store = await ctx.get(Store, case.store_id, "store_id")
    lines = await confirmed_address(ctx, store) if premises.get("location_version") == store.location_version else None
    return {"decision_id": decision.id, "application_id": case.id, "customer_id": case.customer_id, "store_id": case.store_id, "operation_year_id": case.operation_year_id, "letter_no": "",
            "description_en": premises.get("address_line_en") or (lines.line_en if lines else None), "description_kh": premises.get("address_line_kh") or (lines.line_kh if lines else None)}


async def _after_decision(ctx: Ctx, decision: Decision, case: Application, revision: Submission) -> dict[str, Any]:
    if decision.outcome != "APPROVED":
        return {}
    letter = Letter(**await _new_letter(ctx, decision, case, revision))
    ctx.db.add(letter)
    await ctx.db.flush()
    return {"letter": str(letter.id)}


review.AFTER_DECISION.append(_after_decision)


async def _letter_create(ctx: Ctx, data: dict) -> None:
    decision = await ctx.get(Decision, data["decision_id"], "decision_id")
    if decision.state != "APPROVED":
        raise conflict("NOT_APPROVED", "A letter needs an approved decision.", "លិខិតត្រូវការការសម្រេចអនុម័ត។", {"state": decision.state})
    present = (await ctx.db.execute(select(Letter).where(Letter.decision_id == decision.id, Letter.state != "SUPERSEDED"))).scalar_one_or_none()
    if present:       # the approval makes the letter by itself
        raise conflict("DUPLICATE_LETTER", "This decision has its letter already.", "ការសម្រេចនេះមានលិខិតរួចហើយ។", {"reference": str(present.id), "letter_no": present.letter_no or None, "state": present.state})
    revision = await _approved(ctx, Letter(decision_id=decision.id))
    data |= {**await _new_letter(ctx, decision, await ctx.get(Application, revision.application_id, "decision_id"), revision), **{k: v for k, v in data.items() if v}}


async def _issue(ctx: Ctx, row: Letter, p: dict) -> dict:
    """BR-LIC-02 and the checks of SRS 19: decision, policy of today, address, writer, then the number."""
    decision = await ctx.get(Decision, row.decision_id, "decision_id")
    case = (await ctx.db.execute(select(Application).where(Application.id == row.application_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    if decision.state != "APPROVED" or case.state != "APPROVED":
        raise conflict("NOT_APPROVED", "This case is not approved.", "ករណីនេះមិនទាន់ត្រូវបានអនុម័តទេ។", {"decision": decision.state, "application": case.state})
    await assert_writer(ctx.db)
    revision, policy = await _approved(ctx, row), await _policy_of(ctx, row)
    if seal(revision.payload) != revision.digest:
        raise conflict("REVISION_CHANGED", "The approved revision does not match its digest any more. Tell operations.", "កំណែដែលបានអនុម័តមិនត្រូវគ្នានឹងតម្លៃផ្ទៀងផ្ទាត់ទេ។")
    if policy is None:
        raise conflict("POLICY_NOT_BOUND", "Intake has to bind the licence class of this case first (Case policies).", "មន្ត្រីទទួលពាក្យត្រូវភ្ជាប់ថ្នាក់អាជ្ញាបណ្ណនៃករណីនេះជាមុនសិន។")
    store, facts = await ctx.get(Store, row.store_id, "store_id"), await _facts(ctx, row)
    if store.location_version != facts["premises"].get("location_version"):
        raise conflict("PREMISES_MOVED", "The store moved after the approval. The new place needs a new review.", "ហាងបានផ្លាស់ទីក្រោយការអនុម័ត។ ទីតាំងថ្មីត្រូវការការពិនិត្យថ្មី។")
    open_points = await certification(ctx, store)
    if open_points:
        raise conflict("ADDRESS_NOT_READY", "The address of the premises is not complete: " + "; ".join(o["message_en"] for o in open_points) + ".", "អាសយដ្ឋានទីតាំងមិនទាន់ពេញលេញ។", {"corrections": open_points})
    await recheck_case(ctx, policy, "ISSUE", p.get("basis"))
    snapshot = await _give_number(ctx, row, facts, policy)
    case.state = "ISSUED"
    approver = await ctx.db.get(User, decision.user_id) if decision.user_id else None
    await emit_event(ctx.db, "letters.issued", f"letters:{row.id}", ctx.me.username, {"decision": str(decision.id), "decision_by": approver.username if approver else None, "letter_no": row.letter_no, "digest": snapshot.digest}, once=True)
    more: dict[str, Any] = {}
    for step in AFTER_ISSUE:
        more |= await step(ctx, row, case) or {}
    return {"letter_no": row.letter_no, "civil_date": str(row.civil_date), "digest": snapshot.digest, **more}


def _issued_before(row: Letter) -> Optional[dict]:
    """A repeated request gets the number of the first one."""
    return {"letter_no": row.letter_no, "civil_date": str(row.civil_date), "issued_before": True} if row.state == "ISSUED" and row.decision_id else None


async def _verify(ctx: Ctx, row: Letter, p: dict) -> dict:
    """imported -> verified: somebody has compared the imported letter with the paper register."""
    missing = [n for n in ("customer_id", "store_id", "operation_year_id") if getattr(row, n) is None]
    if missing:
        raise conflict("LETTER_INCOMPLETE", "Applicant, store and year of this letter must be known.", "ត្រូវស្គាល់អ្នកស្នើសុំ ហាង និងឆ្នាំនៃលិខិតនេះ។", {"missing": missing})
    row.state = "VERIFIED"
    return {"source_ref": p["source_ref"]}


async def _letter_extra(ctx: Ctx, row: Letter) -> dict:
    """NFR-38: approver, sealed revision and the whole chain from one letter."""
    out: dict[str, Any] = {}
    if row.decision_id:
        decision = await ctx.get(Decision, row.decision_id, "decision_id")
        approver = await ctx.db.get(User, decision.user_id) if decision.user_id else None
        revision = await _approved(ctx, row)
        out["decision"] = {"decided_by": approver.username if approver else None, "decided_at": as_utc(decision.decided_at).isoformat() if decision.decided_at else None, "revision_no": revision.revision_no, "digest": revision.digest}
    sealed = (await ctx.db.execute(select(LetterSnapshot).where(LetterSnapshot.letter_id == row.id).order_by(LetterSnapshot.created_at.desc()).limit(1))).scalar_one_or_none()
    if sealed:
        out["snapshot"] = {"state": sealed.state, "digest": sealed.digest, "unchanged": sealed.disposed or seal(sealed.payload_json) == sealed.digest}
    void = (await ctx.db.execute(select(Void).where(Void.letter_id == row.id, Void.state == "CONFIRMED"))).scalar_one_or_none()
    if void:
        out["void"] = {"reason": void.reason, "authorized_by": void.authorized_by}
    for name, mine, other in (("replaced_by", Replacement.letter_id, "successor_ref"), ("replaces", Replacement.successor_ref, "letter_id")):
        link = (await ctx.db.execute(select(Replacement).where(mine == row.id, Replacement.state == "LINKED"))).scalar_one_or_none()
        if link:
            out[name] = {"letter_no": (await ctx.get(Letter, getattr(link, other), "letter_id")).letter_no, "reason": link.reason}
    for step in MORE_ABOUT_LETTER:
        out |= await step(ctx, row)
    return out


register(Resource(
    path="letters", module="lic", model=Letter, title="Letters", ui="UI-LIC-02", api=6, purpose="Issue once per approved decision and retain the original letter number on retry.",
    label=lambda r: " · ".join(filter(None, [r.letter_no or short(r.id), str(r.civil_date) if r.civil_date else None])), search=["letter_no", "description_en", "description_kh"], exact="letter_no", editable=["PENDING"], initial_state="PENDING",
    states=["PENDING", "ISSUED", "SUPERSEDED", "VOIDED", "IMPORTED", "VERIFIED"], duplicate="DUPLICATE_LETTER", place=of_store(Letter.store_id),
    find=lambda like: Letter.store_id.in_(select(Store.id).where(or_(Store.store_no_en.ilike(like, escape="\\"), Store.store_no_kh.ilike(like, escape="\\"), Store.company_id.in_(select(Company.id).where(Company.trading_name.ilike(like, escape="\\")))))),
    fields=[F("letter_no", "Letter no.", required=False, write=False), F("customer_id", "Applicant", ref="customers", required=False, write=False), F("store_id", "Store", ref="stores", required=False, write=False), F("operation_year_id", "Licence year", ref="operation-years", required=False, write=False),
            F("civil_date", "Issued on", "day", required=False, write=False), F("decision_id", "Decision", ref="decisions", edit=False, listed=False), F("date_en", "Date (English)", required=False, write=False, listed=False), F("date_kh", "Date (Khmer)", required=False, write=False, listed=False),
            F("description_en", "Description of the premises (English)", "long", required=False, listed=False), F("description_kh", "Description of the premises (Khmer)", "long", required=False, listed=False), F("source_status", "Status in the old database", required=False, write=False, listed=False)],
    before_create=_letter_create, extra=_letter_extra,
    actions=[Action("issue", "Issue", _issue, states=["PENDING"], api="API-LIC-010", again=_issued_before, help="Takes the next number, sets the date of today and seals the contents. This cannot be undone, only voided.",
                    params=[F("basis", "Basis for keeping the earlier policy", "long", required=False, help="Only when the policy changed after the submission")]),
             Action("verify", "Verify", _verify, states=["IMPORTED"], params=[F("source_ref", "Compared with", help="Page of the paper register, or the paper letter")], help="For a letter of the old database. A renewal accepts only verified letters.")]))


# ─── Sealed contents ───────────────────────────────────────────────────────
async def _snapshot_create(ctx: Ctx, data: dict) -> None:
    """A look at the contents before the issue. The issue seals it with number and date."""
    letter = await ctx.get(Letter, data["letter_id"], "letter_id")
    if await ctx.db.scalar(select(func.count(LetterSnapshot.id)).where(LetterSnapshot.letter_id == letter.id)):
        raise conflict("DUPLICATE_SNAPSHOT", "This letter has its contents already.", "លិខិតនេះមានខ្លឹមសាររួចហើយ។")
    data["payload_json"] = await content_of(ctx, letter)
    data["digest"] = seal(data["payload_json"])


async def _seal(ctx: Ctx, row: LetterSnapshot, p: dict) -> dict:
    """The issue seals by itself. This is for letters of the old database: what was imported must be what is sealed."""
    letter = await ctx.get(Letter, row.letter_id, "letter_id")
    if letter.state not in LIVE:
        raise conflict("LETTER_NOT_ISSUED", "Issue or verify the letter first.", "សូមចេញ ឬផ្ទៀងផ្ទាត់លិខិតជាមុនសិន។", {"state": letter.state})
    if row.disposed or not row.payload_json:
        raise conflict("CONTENTS_REMOVED", "The contents were removed after the retention period.", "ខ្លឹមសារត្រូវបានលុបក្រោយរយៈពេលរក្សាទុក។")
    if row.state == "DRAFT":
        row.payload_json = await content_of(ctx, letter)
        row.digest = seal(row.payload_json)
    elif seal(row.payload_json) != row.digest:
        raise conflict("DIGEST_DIFFERS", "The contents changed since the import.", "ខ្លឹមសារបានផ្លាស់ប្តូរតាំងពីការនាំចូល។")
    row.state = "SEALED"
    return {"digest": row.digest}


PERSONAL = {"lastnamekh", "firstnamekh", "lastnameen", "firstnameen", "nid", "phonenumber", "dob", "name_en", "name_kh"}


PRINTED = ["letter_no", "licence_year", "civil_date", "date_en", "date_kh", "office", "applicant", "premises", "description_en", "description_kh"]      # the database does not keep the order


async def _snapshot_extra(ctx: Ctx, row: LetterSnapshot) -> dict:
    if row.disposed or not row.payload_json:
        return {"content": None}
    content = {k: row.payload_json[k] for k in [*[k for k in PRINTED if k in row.payload_json], *[k for k in row.payload_json if k not in PRINTED]]}
    if not knows_applicants(ctx.me):
        content = {k: v for k, v in content.items() if k not in PERSONAL}
        if isinstance(content.get("applicant"), dict):
            content["applicant"] = {"reference": short(content["applicant"].get("reference") or "")}
    return {"unchanged_since_seal": seal(row.payload_json) == row.digest, "content": content}


register(Resource(
    path="letter-snapshots", module="lic", model=LetterSnapshot, title="Letter snapshots", ui="UI-LIC-03", api=11, purpose="Freeze names, premises, dates and both descriptions together.", patch=False,
    label=lambda r: f"{short(r.id)} · {r.digest[:12]}", search=["digest"], states=["DRAFT", "SEALED", "LEGACY"], duplicate="DUPLICATE_SNAPSHOT", place=of_letter(LetterSnapshot.letter_id),
    fields=[F("letter_id", "Letter", ref="letters"), F("case_policy_id", "Case policy", ref="case-policies", required=False, write=False, listed=False), F("digest", "Digest (SHA-256)", write=False)],
    before_create=_snapshot_create, extra=_snapshot_extra,
    actions=[Action("seal", "Seal", _seal, states=["DRAFT", "LEGACY"], api="API-LIC-014", help="New letters are sealed when they are issued. Use this for a verified letter of the old database.")]))


# ─── Voids ─────────────────────────────────────────────────────────────────
async def _issued(ctx: Ctx, letter_id) -> Letter:
    letter = (await ctx.db.execute(select(Letter).where(Letter.id == letter_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    if letter.state != "ISSUED":
        raise conflict("LETTER_NOT_ISSUED", f"This letter is {letter.state}.", "លិខិតនេះមិនស្ថិតក្នុងស្ថានភាពបានចេញទេ។", {"state": letter.state})
    return letter


async def _needs_issued(ctx: Ctx, data: dict) -> None:
    await _issued(ctx, data["letter_id"])


async def _confirm_void(ctx: Ctx, row: Void, p: dict) -> dict:
    """FR-067: the letter and its number stay, the counter does not go back."""
    letter = await _issued(ctx, row.letter_id)
    letter.state, row.state = "VOIDED", "CONFIRMED"
    await emit_event(ctx.db, "letters.voided", f"letters:{letter.id}", ctx.me.username, {"letter_no": letter.letter_no}, once=True)
    series = await ctx.db.get(NumberSeries, letter.series_id) if letter.series_id else None
    return {"letter_no": letter.letter_no, **({"next_number": f"{series.prefix}{series.last_value + 1}"} if series else {})}


LETTER = F("letter_id", "Letter", ref="letters", edit=False)
register(Resource(
    path="voids", module="lic", model=Void, title="Voids", ui="UI-LIC-04", api=15, purpose="Retain a cancelled number with its explanation and prohibit reuse.",
    label=lambda r: short(r.id), search=["reason", "authorized_by"], states=["DRAFT", "CONFIRMED"], duplicate="DUPLICATE_VOID", place=of_letter(Void.letter_id),
    fields=[LETTER, F("reason", "Reason", "long"), F("authorized_by", "Authorised by", help="Office or order that cancels the licence, such as Director, order 12/2027")],
    before_create=_needs_issued,
    actions=[Action("confirm", "Confirm the void", _confirm_void, states=["DRAFT"], api="API-LIC-019", help="The licence is cancelled. Its number stays in the register and is never used again.")]))


# ─── Replacements ──────────────────────────────────────────────────────────
async def _link(ctx: Ctx, row: Replacement, p: dict) -> dict:
    """FR-069: a corrected certificate is a new letter with a new number. The wrong one stays, superseded."""
    original = await _issued(ctx, row.letter_id)
    await assert_writer(ctx.db)
    store, person = await ctx.get(Store, original.store_id, "store_id"), await ctx.get(Customer, original.customer_id, "customer_id")
    if person.state != "CHECKED" or store.state != "CHECKED":
        raise conflict("RECORDS_NOT_CHECKED", "Intake has to check the corrected applicant and store first.", "មន្ត្រីទទួលពាក្យត្រូវពិនិត្យអ្នកស្នើសុំ និងហាងដែលបានកែតម្រូវជាមុនសិន។", {"applicant": person.state, "store": store.state})
    open_points = await certification(ctx, store)
    if open_points:
        raise conflict("ADDRESS_NOT_READY", "The address of the premises is not complete: " + "; ".join(o["message_en"] for o in open_points) + ".", "អាសយដ្ឋានទីតាំងមិនទាន់ពេញលេញ។", {"corrections": open_points})
    lines = await confirmed_address(ctx, store)
    original.state = "SUPERSEDED"
    await ctx.db.flush()
    successor = Letter(decision_id=original.decision_id, application_id=original.application_id, customer_id=original.customer_id, store_id=original.store_id, operation_year_id=original.operation_year_id, letter_no="",
                       description_en=p.get("description_en") or lines.line_en, description_kh=p.get("description_kh") or lines.line_kh)
    ctx.db.add(successor)
    await ctx.db.flush()
    row.successor_ref = successor.id
    await ctx.db.flush()
    snapshot = await _give_number(ctx, successor, await _facts(ctx, successor), await _policy_of(ctx, successor))
    row.state = "LINKED"
    await emit_event(ctx.db, "letters.issued", f"letters:{successor.id}", ctx.me.username, {"replaces": original.letter_no, "letter_no": successor.letter_no, "digest": snapshot.digest}, once=True)
    for step in AFTER_REPLACEMENT:
        await step(ctx, original, successor)
    return {"original": original.letter_no, "letter_no": successor.letter_no, "digest": snapshot.digest}


AFTER_REPLACEMENT: list = []
register(Resource(
    path="replacements", module="lic", model=Replacement, title="Replacements", ui="UI-LIC-05", api=20, purpose="Retain both letters when correcting a printed certificate.",
    label=lambda r: short(r.id), search=["reason"], states=["DRAFT", "LINKED"], duplicate="DUPLICATE_REPLACEMENT", place=of_letter(Replacement.letter_id),
    fields=[LETTER, F("successor_ref", "New letter", ref="letters", required=False, write=False), F("reason", "Reason", "long", help="What was wrong on the printed certificate")],
    before_create=_needs_issued,
    actions=[Action("link", "Issue the corrected letter", _link, states=["DRAFT"], api="API-LIC-024", help="First let intake correct and check the records. Makes a new letter with a new number from them; the old one stays as superseded.",
                    params=[F("description_en", "Description of the premises (English)", "long", required=False, help="Empty: the confirmed address"), F("description_kh", "Description of the premises (Khmer)", "long", required=False, help="Empty: the confirmed address")])]))

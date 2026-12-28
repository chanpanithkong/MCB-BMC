"""M04 Business premises: companies, stores, the address lines of a licence, relocations and inspections (FR-031 to FR-040)."""
from typing import Any, Optional

from sqlalchemy import select, update

from app.core.exceptions import conflict, unprocessable
from app.models.geography import Village
from app.models.jurisdiction import Jurisdiction, Territory
from app.models.licensing import Company, Customer, SiteAddress, SiteChange, SiteCheck, Store
from app.resources.applicants import short, territory_of
from app.resources.geography import path_of
from app.services.engine import Action, Ctx, F, Resource, register

LINES = {"en": "line_en", "km": "line_kh"}


def of_store(column):
    """Records of a store belong to the district in which the store lies today."""
    return lambda villages: column.in_(select(Store.id).where(Store.village_id.in_(villages)))


# ─── Companies ─────────────────────────────────────────────────────────────
async def _company_create(ctx: Ctx, data: dict) -> None:
    owner = await ctx.get(Customer, data["customer_id"], "customer_id")
    if owner.erased_at or owner.linked_to_id:
        raise conflict("APPLICANT_CLOSED", "This applicant record is closed. Use the one that goes on.", "កំណត់ត្រាអ្នកស្នើសុំនេះត្រូវបានបិទ។ សូមប្រើកំណត់ត្រាដែលបន្ត។")


async def _company_update(ctx: Ctx, row: Company, data: dict) -> None:
    if "trading_name" in data:
        row.state = "DRAFT"


async def _verify_company(ctx: Ctx, row: Company, p: dict) -> dict:
    """BR-SIT-01: nothing is trimmed or joined, two spaces stay two spaces."""
    typed = p.get("as_written")
    if typed is not None and typed != row.trading_name:
        at = next((i for i, (a, b) in enumerate(zip(typed, row.trading_name)) if a != b), min(len(typed), len(row.trading_name)))
        raise unprocessable("NAME_DIFFERS", f"The names differ at character {at + 1}", f"ឈ្មោះខុសគ្នាត្រង់តួអក្សរទី {at + 1}", [{"field": "as_written"}])
    row.state = "VERIFIED"
    return {"preview": row.trading_name, "characters": len(row.trading_name)}


async def _company_extra(ctx: Ctx, row: Company) -> dict:
    region = ctx.me.region("sit", "V")
    stmt = select(Store).where(Store.company_id == row.id).order_by(Store.created_at)
    return {"preview": row.trading_name, "stores": [{"store_no_en": s.store_no_en, "store_no_kh": s.store_no_kh, "state": s.state} for s in (await ctx.db.execute(stmt if region is None else stmt.where(Store.village_id.in_(region)))).scalars()]}


register(Resource(
    path="companies", module="sit", model=Company, title="Companies", ui="UI-SIT-01", api=1, purpose="Preserve the exact business name used on the application.",
    label=lambda r: r.trading_name, search=["trading_name"], editable=["DRAFT", "VERIFIED", "LEGACY"], states=["DRAFT", "VERIFIED", "LEGACY"],
    fields=[F("customer_id", "Applicant", ref="customers", edit=False), F("trading_name", "Trading name", max=300, help="Exactly as on the application, with every space.")],
    before_create=_company_create, before_update=_company_update, extra=_company_extra,
    actions=[Action("verify", "Verify", _verify_company, states=["DRAFT", "LEGACY"], api="API-SIT-005", help="Confirms the name letter by letter.",
                    params=[F("as_written", "Name as on the application", max=300, required=False, help="Type it once more to compare every character.")])]))


# ─── Stores ────────────────────────────────────────────────────────────────
def _numbers(data: dict, row: Optional[Store] = None) -> None:
    """The two printed numbers and the numbers by language tag are one thing in two shapes."""
    present = dict((row.local_numbers if row else None) or {})
    if data.get("local_numbers") is not None:
        present = {k: v for k, v in data["local_numbers"].items() if v}
    for tag, name in (("en", "store_no_en"), ("km", "store_no_kh")):
        if name in data and (data[name] or row is not None or tag not in present):
            present.pop(tag, None)
            if data[name]:
                present[tag] = data[name]
        data[name] = present.get(tag)
    data["local_numbers"] = present


async def _store_create(ctx: Ctx, data: dict) -> None:
    if not data.get("village_id"):
        raise unprocessable("ERR_VALIDATION_FAILED", "Choose a village", "សូមជ្រើសរើសភូមិ", [{"field": "village_id"}])
    _numbers(data)
    data |= {"territory_id": await territory_of(ctx, data["village_id"]), "location_version": 1}


async def _store_update(ctx: Ctx, row: Store, data: dict) -> None:
    if {"store_no_en", "store_no_kh", "local_numbers"} & set(data):
        _numbers(data, row)
    if "village_id" in data:
        row.territory_id = await territory_of(ctx, data["village_id"])


async def _check_store(ctx: Ctx, row: Store, p: dict) -> dict:
    """BR-SIT-02: 007 for the English layout, ០០៧ for the Khmer one. Neither is made from the other."""
    missing = [n for n in ("store_no_en", "store_no_kh", "village_id") if not getattr(row, n)]
    if missing:
        raise unprocessable("STORE_INCOMPLETE", "Enter both stall numbers and the village", "សូមបញ្ចូលលេខតូបទាំងពីរ និងភូមិ",
                            [{"field": n, "message_en": "This field is required", "message_km": "ត្រូវបំពេញព័ត៌មាននេះ"} for n in missing])
    row.state = "CHECKED"
    return {"layouts": layouts(row)}


def layouts(row: Store) -> dict[str, Any]:
    return {**(row.local_numbers or {}), "en": row.store_no_en, "km": row.store_no_kh}


async def required_languages(ctx: Ctx, store: Store) -> list[str]:
    """English and Khmer always (FR-035), and every further official language of the office."""
    node = await ctx.db.get(Territory, store.territory_id) if store.territory_id else None
    office = await ctx.db.get(Jurisdiction, node.jurisdiction_id) if node else None
    return ["en", "km", *[t for t in (office.official_languages if office else []) if t not in LINES]]


def missing_lines(address: Optional[SiteAddress], languages: list[str]) -> list[dict[str, str]]:
    """One correction per missing language (BR-SIT-03, VR-04)."""
    lines = {**((address.localized_lines if address else None) or {}), "en": address.line_en if address else None, "km": address.line_kh if address else None}
    return [{"field": LINES.get(tag, "localized_lines"), "language": tag, "message_en": f"The address line is missing ({tag})", "message_km": f"ខ្វះអាសយដ្ឋាន ({tag})"} for tag in languages if not (lines.get(tag) or "").strip()]


async def confirmed_address(ctx: Ctx, store: Store) -> Optional[SiteAddress]:
    return (await ctx.db.execute(select(SiteAddress).where(SiteAddress.store_id == store.id, SiteAddress.state == "CONFIRMED", SiteAddress.location_version == store.location_version).limit(1))).scalar_one_or_none()


async def certification(ctx: Ctx, store: Store) -> list[dict[str, str]]:
    """What stops a certificate for these premises. M07 asks this before it issues a letter."""
    address = await confirmed_address(ctx, store)
    if address is None:
        return [{"field": "site_address", "message_en": "Confirm the address of the present location", "message_km": "សូមបញ្ជាក់អាសយដ្ឋាននៃទីតាំងបច្ចុប្បន្ន"}]
    return missing_lines(address, await required_languages(ctx, store))


async def valid_check(ctx: Ctx, store: Store) -> Optional[SiteCheck]:
    return (await ctx.db.execute(select(SiteCheck).where(SiteCheck.store_id == store.id, SiteCheck.state == "COMPLETED", SiteCheck.location_version == store.location_version)
                                 .order_by(SiteCheck.checked_on.desc(), SiteCheck.created_at.desc()).limit(1))).scalar_one_or_none()


async def _store_extra(ctx: Ctx, row: Store) -> dict:
    address, check, open_points = await confirmed_address(ctx, row), await valid_check(ctx, row), await certification(ctx, row)
    moves = (await ctx.db.execute(select(SiteChange).where(SiteChange.store_id == row.id, SiteChange.state == "APPLIED").order_by(SiteChange.location_version))).scalars()
    return {
        "path": await path_of(ctx, await ctx.get(Village, row.village_id, "village_id")) if row.village_id else [],
        "address_line_en": address.line_en if address else None, "address_line_kh": address.line_kh if address else None,
        "ready_for_a_certificate": not open_points, **({"to_correct": [p["message_en"] for p in open_points]} if open_points else {}),
        "inspection": {"outcome": check.outcome, "checked_on": check.checked_on} if check else None,
        "location_version": row.location_version, "relocations": [{"effective_on": m.effective_on, "reason": m.reason, "version": m.location_version} for m in moves],
    }


register(Resource(
    path="stores", module="sit", model=Store, title="Stores", ui="UI-SIT-02", api=6, purpose="Retain separate Khmer and English stall numbers.",
    label=lambda r: " / ".join(dict.fromkeys(filter(None, [r.store_no_en, r.store_no_kh]))) or short(r.id), search=["store_no_en", "store_no_kh", "local_numbers"], editable=["DRAFT", "LEGACY"], states=["DRAFT", "CHECKED", "LEGACY"],
    find=lambda like: Store.company_id.in_(select(Company.id).where(Company.trading_name.ilike(like, escape="\\"))), place=lambda villages: Store.village_id.in_(villages),
    fields=[F("company_id", "Company", ref="companies", edit=False), F("store_no_en", "Stall no. (English)", required=False, max=60, help="As printed, such as 007"), F("store_no_kh", "Stall no. (Khmer)", required=False, max=60, help="As printed, such as ០០៧"),
            F("village_id", "Village", ref="villages", required=False), F("local_numbers", "Stall no. in other languages", "map", required=False, listed=False, help="Language tag and number")],
    before_create=_store_create, before_update=_store_update, extra=_store_extra,
    actions=[Action("check", "Check", _check_store, states=["DRAFT", "LEGACY"], api="API-SIT-010", help="Checks both stall numbers and the village. After that the store moves only through a site change.")]))


# ─── Address lines of the licence ──────────────────────────────────────────
STORE = F("store_id", "Store", ref="stores", edit=False)


async def _line_create(ctx: Ctx, data: dict) -> None:
    data["location_version"] = (await ctx.get(Store, data["store_id"], "store_id")).location_version


async def _confirm_lines(ctx: Ctx, row: SiteAddress, p: dict) -> dict:
    store = await ctx.get(Store, row.store_id, "store_id")
    if row.location_version != store.location_version:
        raise conflict("LOCATION_CHANGED", "The store has moved since. Write the address of the new location.", "តូបបានផ្លាស់ទី។ សូមសរសេរអាសយដ្ឋាននៃទីតាំងថ្មី។", {"location_version": store.location_version})
    corrections = missing_lines(row, await required_languages(ctx, store))
    if corrections:
        raise unprocessable("ADDRESS_LINE_MISSING", "The address is missing in: " + ", ".join(c["language"] for c in corrections), "ខ្វះអាសយដ្ឋានជាភាសា៖ " + ", ".join(c["language"] for c in corrections), corrections)
    await ctx.db.execute(update(SiteAddress).where(SiteAddress.store_id == store.id, SiteAddress.state == "CONFIRMED", SiteAddress.id != row.id).values(state="SUPERSEDED"))
    row.state = "CONFIRMED"
    return {"location_version": row.location_version, "ready_for_a_certificate": True}


async def _line_extra(ctx: Ctx, row: SiteAddress) -> dict:
    store = await ctx.get(Store, row.store_id, "store_id")
    missing = missing_lines(row, await required_languages(ctx, store)) if row.state == "DRAFT" else []
    return {"path": await path_of(ctx, await ctx.get(Village, store.village_id, "village_id")) if store.village_id else [], **({"to_correct": [m["message_en"] for m in missing]} if missing else {})}


register(Resource(
    path="site-addresses", module="sit", model=SiteAddress, title="Site addresses", ui="UI-SIT-03", api=11, purpose="Block certification when either required address rendering is absent.",
    label=lambda r: (r.line_en or r.line_kh or short(r.id))[:80], search=["line_en", "line_kh", "localized_lines"], states=["DRAFT", "CONFIRMED", "SUPERSEDED"], place=of_store(SiteAddress.store_id),
    fields=[STORE, F("line_kh", "Address line (Khmer)", required=False, max=500), F("line_en", "Address line (English)", required=False, max=500), F("localized_lines", "Address line in other languages", "map", required=False, listed=False, help="Language tag and address"),
            F("location_version", "Location version", "int", write=False)],
    before_create=_line_create, extra=_line_extra,
    actions=[Action("confirm", "Confirm", _confirm_lines, states=["DRAFT"], api="API-SIT-015", help="Needs the address in every official language. Without it no certificate can be made.")]))


# ─── Relocations ───────────────────────────────────────────────────────────
async def _move(ctx: Ctx, row: SiteChange, p: dict) -> dict:
    """FR-037. Only the store moves. The residence of its owner is another record and is not touched."""
    if row.effective_on > ctx.today():
        raise conflict("NOT_YET_EFFECTIVE", f"This change starts on {row.effective_on}.", "ការផ្លាស់ប្តូរនេះមិនទាន់ចូលជាធរមានទេ។")
    store = (await ctx.db.execute(select(Store).where(Store.id == row.store_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    if store.located_on and row.effective_on < store.located_on:
        raise unprocessable("BEFORE_LAST_MOVE", f"The store moved to its present place on {store.located_on}", f"តូបបានផ្លាស់មកទីតាំងបច្ចុប្បន្ននៅ {store.located_on}", [{"field": "effective_on"}])
    row.old_village_id, row.old_store_no_en, row.old_store_no_kh = store.village_id, store.store_no_en, store.store_no_kh
    numbers = {"store_no_en": row.new_store_no_en or store.store_no_en, "store_no_kh": row.new_store_no_kh or store.store_no_kh}
    _numbers(numbers, store)
    for name, value in numbers.items():
        setattr(store, name, value)
    store.village_id, store.territory_id = row.new_village_id, await territory_of(ctx, row.new_village_id)
    store.location_version += 1
    store.located_on, row.location_version, row.state = row.effective_on, store.location_version, "APPLIED"
    checks = (await ctx.db.execute(update(SiteCheck).where(SiteCheck.store_id == store.id, SiteCheck.state.in_(["DRAFT", "COMPLETED"])).values(state="INVALIDATED"))).rowcount
    lines = (await ctx.db.execute(update(SiteAddress).where(SiteAddress.store_id == store.id, SiteAddress.state.in_(["DRAFT", "CONFIRMED"])).values(state="SUPERSEDED"))).rowcount
    return {"location_version": store.location_version, "inspections_invalidated": checks, "address_lines_to_renew": lines, "residence_of_the_owner_changed": False}


async def _move_extra(ctx: Ctx, row: SiteChange) -> dict:
    store = await ctx.get(Store, row.store_id, "store_id")
    before = row.old_village_id if row.state == "APPLIED" else store.village_id
    return {"from": await path_of(ctx, await ctx.get(Village, before, "village_id")) if before else [], "to": await path_of(ctx, await ctx.get(Village, row.new_village_id, "village_id"))}


register(Resource(
    path="site-changes", module="sit", model=SiteChange, title="Site changes", ui="UI-SIT-04", api=16, purpose="Version relocation independently from the owner's residence.",
    label=lambda r: f"{r.effective_on} · {short(r.store_id)}", search=["reason", "new_store_no_en", "new_store_no_kh"], states=["DRAFT", "APPLIED"], place=of_store(SiteChange.store_id),
    fields=[STORE, F("effective_on", "Effective on", "day"), F("new_village_id", "New village", ref="villages"), F("new_store_no_en", "New stall no. (English)", required=False, max=60, listed=False, help="Empty when it stays the same"),
            F("new_store_no_kh", "New stall no. (Khmer)", required=False, max=60, listed=False, help="Empty when it stays the same"), F("reason", "Reason", "long"), F("location_version", "Location version", "int", required=False, write=False)],
    extra=_move_extra,
    actions=[Action("apply", "Apply", _move, states=["DRAFT"], api="API-SIT-020", help="Moves the store. Inspections and address lines of the old place stop counting.")]))


# ─── Inspections ───────────────────────────────────────────────────────────
async def _check_day(ctx: Ctx, day, store: Store) -> None:
    if day > ctx.today():
        raise unprocessable("ERR_VALIDATION_FAILED", "The day of the inspection is in the future", "ថ្ងៃត្រួតពិនិត្យស្ថិតនៅអនាគត", [{"field": "checked_on"}])
    if store.located_on and day < store.located_on:
        raise unprocessable("BEFORE_LAST_MOVE", f"The store moved to its present place on {store.located_on}", f"តូបបានផ្លាស់មកទីតាំងបច្ចុប្បន្ននៅ {store.located_on}", [{"field": "checked_on"}])


async def _inspection_create(ctx: Ctx, data: dict) -> None:
    store = await ctx.get(Store, data["store_id"], "store_id")
    await _check_day(ctx, data["checked_on"], store)
    data["location_version"] = store.location_version


async def _inspection_update(ctx: Ctx, row: SiteCheck, data: dict) -> None:
    if data.get("checked_on"):
        await _check_day(ctx, data["checked_on"], await ctx.get(Store, row.store_id, "store_id"))


async def _complete(ctx: Ctx, row: SiteCheck, p: dict) -> dict:
    """FR-039: the finding belongs to the location that was inspected."""
    store = await ctx.get(Store, row.store_id, "store_id")
    if row.location_version != store.location_version:
        raise conflict("LOCATION_CHANGED", "The store has moved since. Inspect the new location.", "តូបបានផ្លាស់ទី។ សូមត្រួតពិនិត្យទីតាំងថ្មី។", {"location_version": store.location_version})
    if row.outcome != "PASSED" and not (row.notes or "").strip():
        raise unprocessable("NOTES_REQUIRED", "Write down what was found", "សូមសរសេរអ្វីដែលបានរកឃើញ", [{"field": "notes"}])
    row.state = "COMPLETED"
    return {"location_version": row.location_version, "outcome": row.outcome}


register(Resource(
    path="site-checks", module="sit", model=SiteCheck, title="Site checks", ui="UI-SIT-05", api=21, purpose="Record premises findings against the inspected location version.",
    label=lambda r: f"{r.checked_on} · {r.outcome}", search=["notes"], states=["DRAFT", "COMPLETED", "INVALIDATED"], place=of_store(SiteCheck.store_id),
    fields=[STORE, F("checked_on", "Inspected on", "day"), F("outcome", "Outcome", options=["PASSED", "CONDITIONS", "FAILED"], max=20), F("notes", "Findings", "long", required=False, listed=False), F("location_version", "Location version", "int", write=False)],
    before_create=_inspection_create, before_update=_inspection_update,
    actions=[Action("complete", "Complete", _complete, states=["DRAFT"], api="API-SIT-025", help="Binds the finding to the present location. A later move makes it invalid.")]))

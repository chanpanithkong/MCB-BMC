"""M03 Applicant register: applicants, identity numbers, addresses, other spellings, suspected duplicates (FR-021 to FR-030)."""
from typing import Any, Optional

from sqlalchemy import String, and_, cast, func, or_, select, update

from app.core.exceptions import conflict, unprocessable
from app.core.security import data_cipher, match_key, normal_number, number_hint
from app.models.geography import Village
from app.models.jurisdiction import Jurisdiction
from app.models.languages import NameForm
from app.models.licensing import Address, Alias, Customer, DuplicateCase, Identity
from app.resources.geography import path_of
from app.resources.privacy import CUSTOMER_FIELDS, approved_fields
from app.services.engine import Action, Ctx, F, Resource, register
from app.services.policy import LANGUAGE_TAG


def name_of(r: Customer) -> str:
    return " ".join(filter(None, [r.family_en, r.given_en])) or " ".join(filter(None, [r.family_kh, r.given_kh])) or f"#{str(r.id)[:8]}"


def short(value: Any) -> str:
    return f"#{str(value)[:8]}"


# ─── Applicants ────────────────────────────────────────────────────────────
async def _fields_of_policy(ctx: Ctx, data: dict) -> set[str]:
    """BR-GOV-01: intake asks only for fields with a published purpose, and only people of the named roles do. Gives the required ones."""
    fields: dict[str, dict] = {}
    for office_id in (await ctx.db.execute(select(Jurisdiction.id).where(Jurisdiction.state == "ACTIVE"))).scalars().all():
        for name, entry in (await approved_fields(ctx.db, office_id)).items():
            known = fields.setdefault(name, {"required": False, "roles": set()})
            known["required"] |= entry["required"]
            known["roles"] |= set(entry["roles"])
    refused = [n for n in CUSTOMER_FIELDS if data.get(n) is not None and not (n in fields and fields[n]["roles"] & set(ctx.me.roles))]
    if refused:
        raise unprocessable("FIELD_NOT_APPROVED", "No published data policy lets you ask for this", "មិនមានគោលនយោបាយទិន្នន័យដែលបានផ្សាយអនុញ្ញាតឱ្យសួរព័ត៌មាននេះទេ",
                            [{"field": n, "message_en": "No published data policy allows this field", "message_km": "គោលនយោបាយទិន្នន័យមិនអនុញ្ញាតព័ត៌មាននេះទេ"} for n in refused])
    return {n for n, entry in fields.items() if entry["required"] and n in CUSTOMER_FIELDS}


def _birth_date(ctx: Ctx, dob) -> None:
    """BR-CUS-01, VR-01. There is no lowest age: the SRS leaves that to the law of the office."""
    if dob and dob > ctx.today():
        raise unprocessable("FUTURE_BIRTH_DATE", "The birth date is in the future", "ថ្ងៃខែឆ្នាំកំណើតស្ថិតនៅអនាគត",
                            [{"field": "dob", "message_en": "The birth date is in the future", "message_km": "ថ្ងៃខែឆ្នាំកំណើតស្ថិតនៅអនាគត"}])


def _required(names: set[str], value_of) -> None:
    missing = sorted(n for n in names if not value_of(n))
    if missing:
        raise unprocessable("ERR_VALIDATION_FAILED", "Input validation failed", "ទិន្នន័យបញ្ចូលមិនត្រឹមត្រូវ",
                            [{"field": n, "message_en": "This field is required", "message_km": "ត្រូវបំពេញព័ត៌មាននេះ"} for n in missing])


async def _customer_create(ctx: Ctx, data: dict) -> None:
    _birth_date(ctx, data.get("dob"))
    _required(await _fields_of_policy(ctx, data), data.get)


async def _customer_update(ctx: Ctx, row: Customer, data: dict) -> None:
    if row.erased_at:
        raise conflict("RECORD_ERASED", "The data of this person was erased.", "ទិន្នន័យរបស់បុគ្គលនេះត្រូវបានលុប។")
    _birth_date(ctx, data.get("dob"))
    needed = await _fields_of_policy(ctx, data)
    _required(needed & set(data), data.get)
    if data:
        row.state = "DRAFT"      # what was checked is no longer what is written here


def _digits(column):
    return func.replace(func.replace(func.replace(column, " ", ""), "-", ""), "+855", "0")


async def possible_duplicates(ctx: Ctx, row: Customer) -> list[dict]:
    """Hints only. Two people may share a telephone, so nothing is joined before somebody has decided (FR-029)."""
    found: dict[Any, dict] = {}

    async def look(reason: str, condition) -> None:
        for other in (await ctx.db.execute(select(Customer).where(Customer.id != row.id, Customer.erased_at.is_(None), condition).limit(20))).scalars():
            found.setdefault(other.id, {"applicant": name_of(other), "reference": short(other.id), "customer_id": str(other.id), "reasons": []})["reasons"].append(reason)

    keys = select(Identity.nid_match_key).where(Identity.customer_id == row.id)
    await look("SAME_IDENTITY", Customer.id.in_(select(Identity.customer_id).where(Identity.nid_match_key.in_(keys))))
    if row.phone:
        await look("SAME_PHONE", _digits(Customer.phone) == row.phone.replace(" ", "").replace("-", "").replace("+855", "0"))
    if row.dob:
        for family, given in ((Customer.family_en, Customer.given_en), (Customer.family_kh, Customer.given_kh)):
            a, b = getattr(row, family.key), getattr(row, given.key)
            if a and b:
                await look("SAME_NAME_AND_BIRTH_DATE", and_(func.lower(family) == a.lower(), func.lower(given) == b.lower(), Customer.dob == row.dob))
    decided = {c.other_ref if c.customer_id == row.id else c.customer_id for c in
               (await ctx.db.execute(select(DuplicateCase).where(DuplicateCase.state == "RESOLVED", or_(DuplicateCase.customer_id == row.id, DuplicateCase.other_ref == row.id)))).scalars()}
    return [{**v, "reasons": sorted(set(v["reasons"]))} for k, v in found.items() if k not in decided][:20]


async def _check_customer(ctx: Ctx, row: Customer, p: dict) -> dict:
    if row.erased_at:
        raise conflict("RECORD_ERASED", "The data of this person was erased.", "ទិន្នន័យរបស់បុគ្គលនេះត្រូវបានលុប។")
    _birth_date(ctx, row.dob)
    _required(await _fields_of_policy(ctx, {}), lambda n: getattr(row, n))
    if not any((row.family_kh, row.given_kh, row.family_en, row.given_en)):
        raise unprocessable("NAME_MISSING", "Enter the name of the applicant", "សូមបញ្ចូលឈ្មោះអ្នកស្នើសុំ", [{"field": "family_kh"}])
    row.state = "CHECKED"
    # Names stay out of the outcome, because that goes into the change log
    return {"possible_duplicates": [{"reference": d["reference"], "reasons": d["reasons"]} for d in await possible_duplicates(ctx, row)]}


async def _customer_extra(ctx: Ctx, row: Customer) -> dict:
    db = ctx.db
    addresses = []
    for a in (await db.execute(select(Address).where(Address.customer_id == row.id, Address.state != "SUPERSEDED").order_by(Address.address_kind))).scalars():
        addresses.append({"kind": a.address_kind, "place": await place_text(ctx, a), "state": a.state})
    linked = await ctx.get(Customer, row.linked_to_id, "linked_to_id") if row.linked_to_id else None
    return {
        **({"continue_with": name_of(linked), "continue_with_reference": str(linked.id)} if linked else {}),
        **({"erased_at": row.erased_at} if row.erased_at else {}),
        "identity_numbers": [{"number": i.nid_hint or "•••", "state": i.state} for i in (await db.execute(select(Identity).where(Identity.customer_id == row.id))).scalars()],
        "addresses": addresses,
        "other_spellings": [f"{a.spelling} ({a.locale})" for a in (await db.execute(select(Alias).where(Alias.customer_id == row.id).order_by(Alias.spelling))).scalars()],
        "possible_duplicates": [] if row.erased_at else await possible_duplicates(ctx, row),
    }


async def place_text(ctx: Ctx, row: Address) -> str:
    parts = [f"{label} {value}" for label, value in (("No.", row.house_no), ("St.", row.street_no), ("Gr.", row.group_no)) if value]
    if row.village_id:
        parts += [p["name_en"] for p in reversed(await path_of(ctx, await ctx.get(Village, row.village_id, "village_id")))]
    else:
        parts += [str(v) for v in (row.source_path or {}).values()]
    return ", ".join(parts)


def _also_in(like: str):
    """FR-027: any spelling leads to the person, once. The Khmer legal name stays what it is."""
    def full(a, b):
        return (func.coalesce(a, "") + " " + func.coalesce(b, "")).ilike(like, escape="\\")

    return or_(full(Customer.family_en, Customer.given_en), full(Customer.given_en, Customer.family_en), full(Customer.family_kh, Customer.given_kh),
               Customer.id.in_(select(Alias.customer_id).where(Alias.state == "INDEXED", Alias.spelling.ilike(like, escape="\\"))),
               Customer.id.in_(select(NameForm.customer_id).where(or_(NameForm.display_name.ilike(like, escape="\\"), cast(NameForm.search_aliases, String).ilike(like, escape="\\")))))


APPLICANT = F("customer_id", "Applicant", ref="customers", edit=False)

register(Resource(
    path="customers", module="cus", model=Customer, title="Customers", ui="UI-CUS-01", api=1, purpose="Flag a future birth date without imposing an age threshold.",
    label=name_of, search=["family_en", "given_en", "family_kh", "given_kh", "phone"], find=_also_in, editable=["DRAFT", "CHECKED", "LEGACY"], states=["DRAFT", "CHECKED", "LEGACY"],
    fields=[F("family_kh", "Family name (Khmer)", required=False), F("given_kh", "Given name (Khmer)", required=False), F("family_en", "Family name (English)", required=False), F("given_en", "Given name (English)", required=False),
            F("dob", "Date of birth", "day", required=False), F("gender", "Gender", options=["FEMALE", "MALE", "OTHER"], required=False, max=20, listed=False), F("nationality", "Nationality", required=False, max=60, listed=False),
            F("phone", "Phone", required=False, max=40, listed=False, help="Two people may share a number; they stay two records.")],
    before_create=_customer_create, before_update=_customer_update, extra=_customer_extra,
    actions=[Action("check", "Check", _check_customer, states=["DRAFT", "LEGACY", "CHECKED"], api="API-CUS-005", help="Checks the birth date and the required fields, and names possible duplicates.")]))


# ─── Identity numbers ──────────────────────────────────────────────────────
async def _seal(ctx: Ctx, data: dict, customer_id, own_id=None) -> None:
    number = data.pop("national_id", None)
    if number is None:
        return
    if len(normal_number(number)) < 5:
        raise unprocessable("ERR_VALIDATION_FAILED", "The identity number needs at least 5 letters or digits", "លេខអត្តសញ្ញាណត្រូវមានយ៉ាងតិច ៥ តួ", [{"field": "national_id"}])
    key = match_key(str(ctx.tenant.id), number)
    if await ctx.db.scalar(select(func.count(Identity.id)).where(Identity.customer_id == customer_id, Identity.nid_match_key == key, Identity.id != own_id if own_id else Identity.id.is_not(None))):
        raise conflict("DUPLICATE_IDENTITY", "This applicant has this number already.", "អ្នកស្នើសុំនេះមានលេខនេះរួចហើយ។")
    data |= {"nid_ciphertext": data_cipher().encrypt(number.encode()).decode(), "nid_match_key": key, "nid_hint": number_hint(number)}


async def _identity_create(ctx: Ctx, data: dict) -> None:
    await _seal(ctx, data, data["customer_id"])


async def _identity_update(ctx: Ctx, row: Identity, data: dict) -> None:
    await _seal(ctx, data, row.customer_id, row.id)
    if "nid_match_key" in data:
        row.state = "DRAFT"


async def _match(ctx: Ctx, row: Identity, p: dict) -> dict:
    """BR-CUS-02. A hit opens a case for a person to decide; the number itself appears nowhere."""
    others = (await ctx.db.execute(select(Customer).where(Customer.id != row.customer_id, Customer.id.in_(select(Identity.customer_id).where(Identity.nid_match_key == row.nid_match_key))).order_by(Customer.created_at))).scalars().all()
    candidates = []
    for other in others:
        pair = or_(and_(DuplicateCase.customer_id == row.customer_id, DuplicateCase.other_ref == other.id), and_(DuplicateCase.customer_id == other.id, DuplicateCase.other_ref == row.customer_id))
        case = (await ctx.db.execute(select(DuplicateCase).where(pair).order_by(DuplicateCase.created_at.desc()).limit(1))).scalar_one_or_none()
        if case is None:
            case = DuplicateCase(customer_id=row.customer_id, other_ref=other.id, reason="SAME_IDENTITY", state="DRAFT")
            ctx.db.add(case)
            await ctx.db.flush()
        candidates.append({"applicant": short(other.id), "number": row.nid_hint or "•••", "duplicate_case": short(case.id), "state": case.state})
    row.state = "MATCHED"
    return {"candidates": candidates}


register(Resource(
    path="identities", module="cus", model=Identity, title="Identities", ui="UI-CUS-02", api=6, purpose="Compare normalized identity keys within the authority without exposing full numbers.",
    label=lambda r: r.nid_hint or f"••• {short(r.id)}", search=["nid_hint"], editable=["DRAFT", "MATCHED", "LEGACY"], states=["DRAFT", "MATCHED", "LEGACY"], duplicate="DUPLICATE_IDENTITY",
    fields=[APPLICANT, F("national_id", "Identity number", max=40, secret=True, listed=False, help="Stored encrypted. Afterwards only the last three digits are shown."), F("nid_hint", "Number", required=False, write=False)],
    before_create=_identity_create, before_update=_identity_update,
    actions=[Action("match", "Match", _match, states=["DRAFT", "MATCHED", "LEGACY"], api="API-CUS-010", help="Looks for the same number at other applicants of this authority. A hit opens a duplicate case.")]))


# ─── Addresses ─────────────────────────────────────────────────────────────
async def territory_of(ctx: Ctx, village_id) -> Optional[Any]:
    return (await ctx.get(Village, village_id, "village_id")).territory_id if village_id else None


async def _address_create(ctx: Ctx, data: dict) -> None:
    if not data.get("village_id"):
        raise unprocessable("ERR_VALIDATION_FAILED", "Choose a village", "សូមជ្រើសរើសភូមិ", [{"field": "village_id"}])
    data["territory_id"] = await territory_of(ctx, data["village_id"])


async def _address_update(ctx: Ctx, row: Address, data: dict) -> None:
    if "village_id" in data:
        row.territory_id = await territory_of(ctx, data["village_id"])


async def _confirm_address(ctx: Ctx, row: Address, p: dict) -> dict:
    """BR-CUS-03: birth and residence are two paths. Confirming one replaces only the one of the same kind."""
    if not row.village_id:
        raise unprocessable("PLACE_MISSING", "Choose the village of this address first", "សូមជ្រើសរើសភូមិនៃអាសយដ្ឋាននេះជាមុនសិន", [{"field": "village_id"}])
    replaced = (await ctx.db.execute(update(Address).where(Address.customer_id == row.customer_id, Address.address_kind == row.address_kind, Address.state == "CONFIRMED", Address.id != row.id).values(state="SUPERSEDED"))).rowcount
    row.state = "CONFIRMED"
    return {"kind": row.address_kind, "path": await path_of(ctx, await ctx.get(Village, row.village_id, "village_id")), "replaced": replaced}


async def _address_extra(ctx: Ctx, row: Address) -> dict:
    return {"path": await path_of(ctx, await ctx.get(Village, row.village_id, "village_id")) if row.village_id else [], **({"text_of_the_old_database": row.source_path} if row.source_path else {})}


HOUSE = [F("house_no", "House no.", required=False, max=60), F("street_no", "Street no.", required=False, max=60), F("group_no", "Group no.", required=False, max=60, listed=False)]

register(Resource(
    path="addresses", module="cus", model=Address, title="Addresses", ui="UI-CUS-03", api=11, purpose="Maintain birth and current residence as independent paths.",
    label=lambda r: f"{r.address_kind} · {short(r.id)}", search=["house_no", "street_no", "group_no", "source_path"], editable=["DRAFT", "UNVERIFIED"], states=["DRAFT", "CONFIRMED", "SUPERSEDED", "UNVERIFIED"],
    fields=[APPLICANT, F("address_kind", "Kind", options=["CURRENT", "BIRTH"], max=20, edit=False, help="Birth place and residence are kept apart."), F("village_id", "Village", ref="villages", required=False), *HOUSE],
    before_create=_address_create, before_update=_address_update, extra=_address_extra,
    actions=[Action("confirm", "Confirm", _confirm_address, states=["DRAFT", "UNVERIFIED"], api="API-CUS-015", help="Replaces the confirmed address of the same kind. The other kind stays as it is.")]))


# ─── Other spellings ───────────────────────────────────────────────────────
async def _alias_create(ctx: Ctx, data: dict) -> None:
    data["spelling"] = " ".join(data["spelling"].split())


async def _alias_update(ctx: Ctx, row: Alias, data: dict) -> None:
    if data.get("spelling"):
        data["spelling"] = " ".join(data["spelling"].split())
    row.state = "DRAFT"


async def _index(ctx: Ctx, row: Alias, p: dict) -> dict:
    row.state = "INDEXED"
    person = await ctx.get(Customer, row.customer_id, "customer_id")
    return {"finds": short(person.id), "legal_name_unchanged": True}


register(Resource(
    path="aliases", module="cus", model=Alias, title="Aliases", ui="UI-CUS-04", api=16, purpose="Find alternate English spellings without replacing Khmer legal names.",
    label=lambda r: f"{r.spelling} ({r.locale})", search=["spelling"], editable=["DRAFT", "INDEXED"], states=["DRAFT", "INDEXED"], duplicate="DUPLICATE_ALIAS",
    fields=[APPLICANT, F("spelling", "Spelling", max=300, help="Only for searching. It is never printed."), F("locale", "Language", pattern=LANGUAGE_TAG, max=20, default="en", help="Language tag, such as km, en or zh-Hans")],
    before_create=_alias_create, before_update=_alias_update,
    actions=[Action("index", "Index", _index, states=["DRAFT"], api="API-CUS-020", help="From now on a search for this spelling finds the applicant.")]))


# ─── Suspected duplicates ──────────────────────────────────────────────────
async def _case_create(ctx: Ctx, data: dict) -> None:
    pair = (data["customer_id"], data["other_ref"])
    if pair[0] == pair[1]:
        raise unprocessable("SAME_RECORD", "Choose two different applicants", "សូមជ្រើសរើសអ្នកស្នើសុំពីរផ្សេងគ្នា", [{"field": "other_ref"}])
    if await ctx.db.scalar(select(func.count(DuplicateCase.id)).where(DuplicateCase.state == "DRAFT", DuplicateCase.customer_id.in_(pair), DuplicateCase.other_ref.in_(pair))):
        raise conflict("DUPLICATE_CASE_OPEN", "These two applicants wait for a decision already.", "អ្នកស្នើសុំទាំងពីរនេះកំពុងរង់ចាំការសម្រេចរួចហើយ។")


async def _resolve(ctx: Ctx, row: DuplicateCase, p: dict) -> dict:
    """FR-029. Both records stay. After SAME_PERSON the other one points at the one to go on with."""
    kept, other = await ctx.get(Customer, row.customer_id, "customer_id"), await ctx.get(Customer, row.other_ref, "other_ref")
    row.outcome, row.notes, row.state = p["decision"], p["notes"], "RESOLVED"
    if p["decision"] == "SAME_PERSON":
        if kept.linked_to_id:
            raise conflict("ALREADY_LINKED", "The first applicant points at another record already. Use that one.", "អ្នកស្នើសុំទីមួយបានភ្ជាប់ទៅកំណត់ត្រាផ្សេងរួចហើយ។", {"reference": str(kept.linked_to_id)})
        for person in (await ctx.db.execute(select(Customer).where(or_(Customer.id == other.id, Customer.linked_to_id == other.id)))).scalars():
            person.linked_to_id = kept.id
    elif other.linked_to_id == kept.id:
        other.linked_to_id = None
    elif kept.linked_to_id == other.id:
        kept.linked_to_id = None
    return {"decision": p["decision"], "linked": p["decision"] == "SAME_PERSON", "continue_with": short(kept.id) if p["decision"] == "SAME_PERSON" else None}


async def _case_extra(ctx: Ctx, row: DuplicateCase) -> dict:
    """What the two records have in common, side by side and without identity numbers."""
    a, b = await ctx.get(Customer, row.customer_id, "customer_id"), await ctx.get(Customer, row.other_ref, "other_ref")
    return {"comparison": [{"field": n, "applicant": getattr(a, n), "other": getattr(b, n), "same": getattr(a, n) is not None and getattr(a, n) == getattr(b, n)} for n in CUSTOMER_FIELDS]}


register(Resource(
    path="duplicate-cases", module="cus", model=DuplicateCase, title="Duplicate cases", ui="UI-CUS-05", api=21, purpose="Require a recorded decision before linking suspected duplicates.",
    label=lambda r: f"{short(r.customer_id)} = {short(r.other_ref)} ?", search=["reason", "notes"], states=["DRAFT", "RESOLVED"], duplicate="DUPLICATE_CASE_OPEN",
    fields=[F("customer_id", "Applicant", ref="customers", edit=False, help="The record that goes on when both are one person."), F("other_ref", "Other applicant", ref="customers", edit=False), F("reason", "Reason", "long", help="Why somebody suspects one person"),
            F("outcome", "Decision", options=["SAME_PERSON", "DIFFERENT_PEOPLE"], max=20, required=False, write=False), F("notes", "Notes", "long", required=False, write=False, listed=False)],
    before_create=_case_create, extra=_case_extra,
    actions=[Action("resolve", "Resolve", _resolve, states=["DRAFT"], api="API-CUS-025", help="Until this decision both applicants stay apart.",
                    params=[F("decision", "Decision", options=["DIFFERENT_PEOPLE", "SAME_PERSON"], max=20), F("notes", "Notes", "long", help="What was compared, such as both identity cards")])]))

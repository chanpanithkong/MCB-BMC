"""M14 Languages and formats."""
import hashlib
import re
from datetime import date
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import func, select

from app.core.exceptions import conflict, forbidden, unprocessable
from app.models.base import as_utc, utc_now
from app.models.jurisdiction import Jurisdiction
from app.models.languages import CurrencyRule, FormatProfile, LocalePack, NameForm, TemplateReview
from app.models.licensing import Template
from app.services import layouts
from app.services.common import get_system_settings
from app.services.documents import font_digest, missing_glyphs
from app.services.engine import Action, Ctx, F, Resource, register
from app.services.policy import DIGITS, ERA_OFFSET, LANGUAGE_TAG, ROUNDING, fallback_chain, format_civil, merged_strings, month_bounds, published_packs, quantize

OFFICE = F("jurisdiction_id", "Office", ref="jurisdictions", edit=False)
TAG = F("language_tag", "Language", pattern=LANGUAGE_TAG, max=20, edit=False, help="A tag such as km, en or ar")


# ─── Locale packs ──────────────────────────────────────────────────────────
async def _pack_create(ctx: Ctx, data: dict) -> None:
    last = await ctx.db.scalar(select(func.max(LocalePack.revision_no)).where(LocalePack.jurisdiction_id == data["jurisdiction_id"], LocalePack.language_tag == data["language_tag"]))
    data["revision_no"] = (last or 0) + 1
    data["strings"] = data.get("strings") or {}


async def _publish_pack(ctx: Ctx, row: LocalePack, p: dict) -> dict:
    live = await published_packs(ctx.db, row.jurisdiction_id)
    before = live.get(row.language_tag)
    fallbacks = {t: x.fallback_tag for t, x in live.items()} | {row.language_tag: row.fallback_tag}
    chain = fallback_chain(row.language_tag, fallbacks)
    for tag in live:                        # the change must not break the chain of another language
        fallback_chain(tag, fallbacks)
    if before and before.id != row.id:
        before.state = "SUPERSEDED"
    row.state = "PUBLISHED"
    return {"fallback_chain": chain, "replaced_revision": before.revision_no if before and before.id != row.id else None}


async def _resolve_texts(ctx: Ctx, row: LocalePack, p: dict) -> dict:
    packs = {**await published_packs(ctx.db, row.jurisdiction_id), row.language_tag: row}
    chain = fallback_chain(row.language_tag, {t: x.fallback_tag for t, x in packs.items()})
    texts = {}
    for key in p["texts"]:
        source = next((t for t in chain if (packs[t].strings or {}).get(key)), None)
        texts[key] = {"text": packs[source].strings[key] if source else key, "language": source or "en"}
    return {"direction": row.direction, "fallback_chain": chain, "texts": texts}


async def _pack_extra(ctx: Ctx, row: LocalePack) -> dict:
    packs = {**await published_packs(ctx.db, row.jurisdiction_id), row.language_tag: row}
    try:
        return {"translated": len([v for v in (row.strings or {}).values() if v]), "with_fallback": len(merged_strings(row.language_tag, packs))}
    except Exception:
        return {"translated": len(row.strings or {}), "with_fallback": None}


register(Resource(
    path="locale-packs", module="loc", model=LocalePack, title="Locale packs", ui="UI-LOC-01", api=1, purpose="Validate an ordered interface fallback chain without loops and preserve draft values across language changes.",
    label=lambda r: f"{r.language_tag} · {r.revision_no}", search=["language_tag"], states=["DRAFT", "PUBLISHED", "SUPERSEDED"],
    fields=[OFFICE, TAG, F("direction", "Direction", options=["ltr", "rtl"], default="ltr", max=3), F("revision_no", "Revision", "int", write=False),
            F("fallback_tag", "Falls back to", pattern=LANGUAGE_TAG, max=20, required=False, help="Used for texts without a translation"), F("strings", "Texts", "map", required=False, listed=False, help="English text and its translation")],
    before_create=_pack_create, extra=_pack_extra,
    actions=[Action("publish", "Publish", _publish_pack, states=["DRAFT"], api="API-LOC-005", help="Checks the fallback languages and replaces the revision before."),
             Action("resolve", "Try texts", _resolve_texts, letter="V", params=[F("texts", "English texts", "tags")], help="Shows what people will read, and in which language.")]))


# ─── Name forms ────────────────────────────────────────────────────────────
SCRIPTS = {"Khmr": (0x1780, 0x17FF), "Latn": (0x41, 0x24F), "Arab": (0x600, 0x6FF), "Thai": (0xE00, 0xE7F), "Hans": (0x4E00, 0x9FFF), "Hant": (0x4E00, 0x9FFF)}


def _check_name(name: str, script: str) -> None:
    span = SCRIPTS.get(script)
    if span and not any(span[0] <= ord(c) <= span[1] for c in name):
        raise unprocessable("WRONG_SCRIPT", f"The name has no {script} letters", "ឈ្មោះមិនមានអក្សរនៃប្រភេទអក្សរនេះទេ", [{"field": "display_name"}])


async def _name_create(ctx: Ctx, data: dict) -> None:
    data["display_name"] = " ".join(data["display_name"].split())     # one or many parts, never an invented family name
    data["search_aliases"] = [a.strip() for a in data.get("search_aliases") or [] if a.strip()]
    _check_name(data["display_name"], data["script_code"])


async def _name_update(ctx: Ctx, row: NameForm, data: dict) -> None:
    if "display_name" in data:
        data["display_name"] = " ".join(data["display_name"].split())
    if data.get("search_aliases", ()) is None:
        data["search_aliases"] = []
    _check_name(data.get("display_name", row.display_name), data.get("script_code", row.script_code))


async def _verify_name(ctx: Ctx, row: NameForm, p: dict) -> dict:
    row.evidence_ref = p.get("evidence_ref") or row.evidence_ref
    if not row.evidence_ref:
        raise unprocessable("EVIDENCE_REQUIRED", "Name the document that shows this spelling", "សូមបញ្ជាក់ឯកសារដែលបង្ហាញអក្ខរាវិរុទ្ធនេះ", [{"field": "evidence_ref"}])
    for other in (await ctx.db.execute(select(NameForm).where(NameForm.customer_id == row.customer_id, NameForm.language_tag == row.language_tag, NameForm.state == "VERIFIED", NameForm.id != row.id))).scalars():
        other.state = "SUPERSEDED"
    row.state, row.verified_by = "VERIFIED", ctx.me.username
    return {"printed_as_given": True, "missing_glyphs": missing_glyphs(row.display_name)}


def _hide_name(me, row, item) -> None:
    if not (me.has_permission("cus", "V") or me.has_permission("lic", "M") or me.has_permission("loc", "M", "name-forms")):
        item["display_name"], item["search_aliases"], item["label"] = "•••", [], f"{row.language_tag} · #{str(row.id)[:8]}"


register(Resource(
    path="name-forms", module="loc", model=NameForm, title="Name forms", ui="UI-LOC-02", api=6, purpose="Store the verified full legal spelling for each applicable language without requiring two name parts.",
    label=lambda r: f"{r.display_name} ({r.language_tag})", search=["display_name", "search_aliases"], states=["DRAFT", "VERIFIED", "SUPERSEDED"],
    fields=[F("customer_id", "Applicant", ref="customers", edit=False), TAG, F("display_name", "Full legal name", max=300, help="Exactly as in the identity document. One part is enough."),
            F("script_code", "Script", pattern=r"^[A-Z][a-z]{3}$", max=4, help="Four letters: Khmr, Latn, Arab"), F("search_aliases", "Other spellings for searching", "tags", required=False, listed=False, help="Never printed"),
            F("evidence_ref", "Evidence", required=False, listed=False), F("verified_by", "Verified by", required=False, write=False)],
    before_create=_name_create, before_update=_name_update, hide=_hide_name,
    actions=[Action("verify", "Verify", _verify_name, states=["DRAFT"], api="API-LOC-010", params=[F("evidence_ref", "Evidence", required=False)], help="Confirms this spelling for printing and replaces the one before.")]))


# ─── Format profiles ───────────────────────────────────────────────────────
async def _format_check(ctx: Ctx, data: dict, row: FormatProfile | None = None) -> None:
    pattern = data.get("date_pattern")
    if pattern is not None and not all(re.search(p, pattern) for p in ("d", "M", "yyyy")):
        raise unprocessable("ERR_VALIDATION_FAILED", "The pattern needs d, M and yyyy, for example dd MMMM yyyy", "ទម្រង់ត្រូវមាន d, M និង yyyy", [{"field": "date_pattern"}])


async def _format_update(ctx: Ctx, row: FormatProfile, data: dict) -> None:
    await _format_check(ctx, data)
    row.state = "DRAFT"


async def _preview(ctx: Ctx, row: FormatProfile, p: dict) -> dict:
    """FR-135: the legal day is a civil date, so the text is the same for every viewer. FR-136: months begin at local midnight."""
    office = await ctx.get(Jurisdiction, row.jurisdiction_id, "jurisdiction_id")
    day: date = p["civil_date"]
    starts, ends = month_bounds(day.year, day.month, ZoneInfo(office.time_zone))
    row.state = "PREVIEWED"
    return {"stored_date": day.isoformat(), "display": format_civil(day, row), "time_zone": office.time_zone, "month_starts_utc": starts.isoformat(), "month_ends_utc": ends.isoformat(),
            "month_hours": (ends - starts).total_seconds() / 3600}


register(Resource(
    path="format-profiles", module="loc", model=FormatProfile, title="Format profiles", ui="UI-LOC-03", api=11, purpose="Derive display dates from a civil date without moving the legal day when the viewer changes time zone.",
    label=lambda r: f"{r.language_tag} · {r.date_pattern}", search=["language_tag", "calendar_code", "date_pattern"], editable=None, states=["DRAFT", "PREVIEWED"],
    fields=[OFFICE, F("language_tag", "Language", pattern=LANGUAGE_TAG, max=20), F("calendar_code", "Calendar", options=list(ERA_OFFSET), max=20, default="gregorian", help="buddhist adds 543 years"),
            F("date_pattern", "Date pattern", max=40, default="dd MMMM yyyy"), F("numbering_system", "Digits", options=list(DIGITS), max=10, default="latn"),
            F("first_weekday", "First day of the week", options=["monday", "sunday", "saturday"], max=10, default="monday")],
    before_create=_format_check, before_update=_format_update,
    actions=[Action("preview", "Preview", _preview, api="API-LOC-015", params=[F("civil_date", "Date", "day")], help="Shows the printed date and the limits of its month.")]))


# ─── Currency rules ────────────────────────────────────────────────────────
async def _validate_rule(ctx: Ctx, row: CurrencyRule, p: dict) -> dict:
    same = await ctx.db.scalar(select(func.count(CurrencyRule.id)).where(CurrencyRule.jurisdiction_id == row.jurisdiction_id, CurrencyRule.currency_code == row.currency_code,
                                                                        CurrencyRule.effective_at == row.effective_at, CurrencyRule.state == "VALIDATED", CurrencyRule.id != row.id))
    if same:
        raise conflict("DUPLICATE_RULE", "Another rule of this currency starts at the same moment.", "មានវិធានមួយទៀតនៃរូបិយប័ណ្ណនេះចាប់ផ្តើមនៅពេលតែមួយ។")
    row.state = "VALIDATED"
    return {"example": quantize("10.1250", row)}


async def _round(ctx: Ctx, row: CurrencyRule, p: dict) -> dict:
    if as_utc(row.effective_at) > utc_now():
        raise conflict("NOT_YET_EFFECTIVE", "This rule is not in force yet.", "វិធាននេះមិនទាន់ចូលជាធរមានទេ។")
    return quantize(p["amount"], row)


register(Resource(
    path="currency-rules", module="loc", model=CurrencyRule, title="Currency rules", ui="UI-LOC-04", api=16, purpose="Quantize optional payment receipts on the server under the active currency rule.",
    label=lambda r: f"{r.currency_code} · {r.fraction_digits}", search=["currency_code"], states=["DRAFT", "VALIDATED"],
    fields=[OFFICE, F("currency_code", "Currency", pattern=r"^[A-Z]{3}$", max=3, help="USD or KHR"), F("fraction_digits", "Decimal places", "int"), F("rounding_mode", "Rounding", options=list(ROUNDING), max=12, default="HALF_UP"),
            F("effective_at", "In force from", "time")],
    actions=[Action("validate", "Validate", _validate_rule, states=["DRAFT"], api="API-LOC-020"),
             Action("quantize", "Round an amount", _round, letter="V", states=["VALIDATED"], params=[F("amount", "Amount", max=30)], help="Keeps what was entered, the result and the rule.")]))


# ─── Template reviews ──────────────────────────────────────────────────────
async def render_proof(ctx: Ctx, row: TemplateReview) -> tuple[bytes, list[str]]:
    """The real page of this template, filled with the longest name and address."""
    template, pack = await ctx.get(Template, row.template_id, "template_id"), await ctx.get(LocalePack, row.locale_pack_id, "locale_pack_id")
    return layouts.draw(template.form_kind, template.variant, layouts.Words(template.locale, pack.strings), layouts.sample(template.form_kind, row.longest_name, row.longest_address), office=ctx.tenant.office_name, heading=await national_heading(ctx),
                        paper=template.paper_format, reference=reference_of(template, pack), created=as_utc(row.created_at), right_to_left=pack.direction == "rtl", office_kh=await khmer_name(ctx))


async def khmer_name(ctx: Ctx) -> str:
    """The Khmer name of the office from the settings, for layout C."""
    return (await get_system_settings(ctx.db)).org_name_km or ctx.tenant.office_name


async def national_heading(ctx: Ctx) -> bool:
    """Only offices in Cambodia print the heading of the kingdom."""
    return bool(await ctx.db.scalar(select(func.count(Jurisdiction.id)).where(Jurisdiction.country_code == "KH")))


def reference_of(template: Template, pack: LocalePack, *more: str) -> str:
    """WF-14: from a printed page one finds the layout, the revision of its texts and the exact font set."""
    return " · ".join([f"{template.form_kind} {template.variant} {template.locale} {template.revision_no}", f"text {pack.revision_no}", f"font {font_digest()[:12]}", *more])


async def signed_proof(ctx: Ctx, template: Template) -> Optional[TemplateReview]:
    """The signature that covers the page as it is drawn today, with today's fonts (FR-139)."""
    for row in (await ctx.db.execute(select(TemplateReview).where(TemplateReview.template_id == template.id, TemplateReview.state == "SIGNED", TemplateReview.font_digest == font_digest()).order_by(TemplateReview.decided_at.desc()))).scalars():
        if row.proof_ref == hashlib.sha256((await render_proof(ctx, row))[0]).hexdigest():
            return row
    return None


async def _review_check(ctx: Ctx, data: dict, row: TemplateReview | None = None) -> None:
    template = await ctx.get(Template, data.get("template_id") or row.template_id, "template_id")
    pack = await ctx.get(LocalePack, data.get("locale_pack_id") or row.locale_pack_id, "locale_pack_id")
    if pack.language_tag != template.locale:
        raise unprocessable("WRONG_LANGUAGE", "Template and locale pack have different languages", "គំរូ និងកញ្ចប់ភាសាមានភាសាខុសគ្នា", [{"field": "locale_pack_id"}])


async def _review_update(ctx: Ctx, row: TemplateReview, data: dict) -> None:
    await _review_check(ctx, data, row)
    row.state, row.proof_ref, row.findings = "DRAFT", None, []


async def _render(ctx: Ctx, row: TemplateReview, p: dict) -> dict:
    data, row.findings = await render_proof(ctx, row)
    row.font_digest, row.proof_ref = font_digest(), hashlib.sha256(data).hexdigest()
    row.state = "REJECTED" if row.findings else "RENDERED"
    return {"findings": row.findings}


async def _sign(ctx: Ctx, row: TemplateReview, p: dict) -> dict:
    if row.created_by == ctx.me.id:
        raise forbidden("The author of a proof cannot sign it")
    if row.font_digest != font_digest() or row.proof_ref != hashlib.sha256((await render_proof(ctx, row))[0]).hexdigest():
        raise conflict("PROOF_OUTDATED", "Font or layout changed since this proof was made. Make a new proof.", "ពុម្ពអក្សរ ឬប្លង់បានផ្លាស់ប្តូរ។ សូមបង្កើតភស្តុតាងថ្មី។")
    pack = await ctx.get(LocalePack, row.locale_pack_id, "locale_pack_id")
    if pack.state != "PUBLISHED":
        raise conflict("PACK_NOT_PUBLISHED", "Publish the locale pack first.", "សូមផ្សាយកញ្ចប់ភាសាជាមុនសិន។")
    row.state, row.reviewer_id = "SIGNED", ctx.me.id
    return {"font_digest": row.font_digest, "proof_ref": row.proof_ref}


async def missing_proofs(db, office: Jurisdiction, form_kind: str) -> list[dict]:
    """FR-139: every variant of the form in every official language needs a signed proof with the present font."""
    templates = (await db.execute(select(Template).where(Template.form_kind == form_kind, Template.state.in_(["DRAFT", "PUBLISHED"])))).scalars().all()
    variants = sorted({t.variant for t in templates}) or ["A"]
    signed = set((await db.execute(select(TemplateReview.template_id).where(TemplateReview.state == "SIGNED", TemplateReview.font_digest == font_digest()))).scalars())
    latest: dict = {}
    for t in sorted(templates, key=lambda t: (t.state == "PUBLISHED", t.revision_no)):
        latest[(t.variant, t.locale)] = t
    return [{"form_kind": form_kind, "variant": v, "language": lang} for v in variants for lang in office.official_languages if (v, lang) not in latest or latest[(v, lang)].id not in signed]


register(Resource(
    path="template-reviews", module="loc", model=TemplateReview, title="Template reviews", ui="UI-LOC-05", api=21, purpose="Require an approved proof for each mandatory document language and variant.",
    label=lambda r: f"#{str(r.id)[:8]}", search=["proof_ref", "longest_name"], editable=["DRAFT", "RENDERED", "REJECTED"], states=["DRAFT", "RENDERED", "REJECTED", "SIGNED"],
    fields=[F("template_id", "Template", ref="templates", edit=False), F("locale_pack_id", "Locale pack", ref="locale-packs"), F("longest_name", "Longest approved name", max=300, listed=False), F("longest_address", "Longest approved address", "long", listed=False),
            F("findings", "Findings", "tags", required=False, write=False), F("proof_ref", "Proof", required=False, write=False, listed=False), F("font_digest", "Font", required=False, write=False, listed=False), F("reviewer_id", "Signed by", ref="users", required=False, write=False)],
    before_create=_review_check, before_update=_review_update,
    actions=[Action("render", "Make the proof", _render, states=["DRAFT", "RENDERED", "REJECTED"], help="Sets the longest name and address at full size and looks for missing letters and overflow."),
             Action("sign-proof", "Sign the proof", _sign, letter="A", states=["RENDERED"], api="API-LOC-025", help="By a registrar who did not make it.")]))

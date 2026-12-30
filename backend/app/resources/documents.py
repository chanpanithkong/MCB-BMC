"""M09 Document production: templates, certificates, receipts, print jobs and reprints (FR-081 to FR-090).

    approved template + sealed letter -> certificate -> print job: one original per document and language -> reprint: marked copy
"""
import uuid
from datetime import timedelta
from decimal import Decimal
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select, text

from app.core.config import get_settings
from app.core.exceptions import conflict, unprocessable
from app.models.auth import User
from app.models.base import as_utc, utc_now
from app.models.jurisdiction import Jurisdiction
from app.models.languages import CurrencyRule, LocalePack
from app.models.licensing import Application, Customer, Letter, LetterSnapshot, OperationYear, Renewal, Submission, Template
from app.models.printing import Certificate, PrintJob, Receipt, Reprint
from app.resources import letters
from app.resources.applicants import short
from app.resources.intake import of_application, seal
from app.resources.languages import khmer_name, missing_proofs, national_heading, reference_of, signed_proof
from app.resources.letters import LIVE, USUAL, of_letter
from app.services import layouts
from app.services.attachments import digest as file_digest
from app.services.common import get_system_settings
from app.services.engine import Action, Ctx, F, Resource, register
from app.services.policy import LANGUAGE_TAG, currency_rule_at, format_civil, quantize
from app.services.print_files import COPY, keep, stored

PRINT_AGAIN = timedelta(minutes=15)        # a jam or a reload right after the first print is no second print


# ─── Templates ─────────────────────────────────────────────────────────────
async def _template_create(ctx: Ctx, data: dict) -> None:
    same = (Template.form_kind == data["form_kind"], Template.variant == data["variant"], Template.locale == data["locale"])
    data["revision_no"] = (await ctx.db.scalar(select(func.max(Template.revision_no)).where(*same)) or 0) + 1


async def _approved(ctx: Ctx, template: Template):
    """The signed proof of this template, or the refusal that names what is missing (FR-139, RK-08)."""
    proof = await signed_proof(ctx, template)
    if proof is None:
        raise conflict("PROOF_MISSING", f"The template in {template.locale} has no signed proof for the present layout and font.", "គំរូនេះមិនទាន់មានភស្តុតាងដែលបានចុះហត្ថលេខាសម្រាប់ប្លង់ និងពុម្ពអក្សរបច្ចុប្បន្នទេ។",
                       {"missing": [{"form_kind": template.form_kind, "variant": template.variant, "language": template.locale}]})
    return proof


async def _publish(ctx: Ctx, row: Template, p: dict) -> dict:
    proof = await _approved(ctx, row)
    pack = await ctx.get(LocalePack, proof.locale_pack_id, "locale_pack_id")
    missing = [m for m in await missing_proofs(ctx.db, await ctx.get(Jurisdiction, pack.jurisdiction_id, "jurisdiction_id"), row.form_kind) if m["variant"] == row.variant]
    if missing:
        raise conflict("PROOF_MISSING", "Every official language needs a signed proof first: " + ", ".join(m["language"] for m in missing) + ".", "ភាសាផ្លូវការនីមួយៗត្រូវមានភស្តុតាងដែលបានចុះហត្ថលេខាជាមុនសិន។", {"missing": missing})
    before = (await ctx.db.execute(select(Template).where(Template.form_kind == row.form_kind, Template.variant == row.variant, Template.locale == row.locale, Template.state == "PUBLISHED").with_for_update())).scalars().all()
    for old in before:
        old.state = "SUPERSEDED"
    row.state = "PUBLISHED"
    return {"proof": str(proof.id), "font_digest": proof.font_digest, "replaced_revision": before[0].revision_no if before else None}


async def _retire(ctx: Ctx, row: Template, p: dict) -> dict:
    row.state = "RETIRED"
    return {"reason": p["reason"]}


async def _template_extra(ctx: Ctx, row: Template) -> dict:
    proof = await signed_proof(ctx, row)
    return {"form": layouts.FORMS.get(row.form_kind, row.form_kind), "signed_proof": {"signed_on": as_utc(proof.decided_at).isoformat(), "font_digest": proof.font_digest} if proof else None}


register(Resource(
    path="templates", module="doc", model=Template, title="Templates", ui="UI-DOC-01", api=1, purpose="Select the old-licence request layout for renewal and the new-licence layout for a first request.",
    label=lambda r: f"{r.form_kind} {r.variant} · {r.locale} · {r.revision_no}", search=["form_kind", "locale"], states=["DRAFT", "PUBLISHED", "SUPERSEDED", "RETIRED"], duplicate="DUPLICATE_TEMPLATE",
    fields=[F("form_kind", "Form", options=list(layouts.FORMS), max=40, edit=False), F("variant", "Variant", options=layouts.VARIANTS, default="A", max=20, edit=False, help="A: whole page with heading. B: for paper with a printed letterhead. C: the pages of the old Access database."),
            F("locale", "Language", pattern=LANGUAGE_TAG, max=20, edit=False, help="A tag such as km or en"), F("paper_format", "Paper", options=["A4", "LETTER"], default="A4", max=20), F("revision_no", "Revision", "int", write=False)],
    before_create=_template_create, extra=_template_extra,
    actions=[Action("publish", "Publish", _publish, states=["DRAFT"], api="API-DOC-005", help="Needs a signed proof in every official language (Template reviews). Replaces the revision before."),
             Action("retire", "Take out of use", _retire, states=["PUBLISHED"], params=[F("reason", "Reason", "long")], help="Nothing new is printed with it. Copies of papers that exist stay possible.")]))


# ─── Drawing ───────────────────────────────────────────────────────────────
async def _draw(ctx: Ctx, template: Template, content: dict[str, Any], created, reference: str) -> tuple[bytes, Any]:
    proof = await _approved(ctx, template)
    pack = await ctx.get(LocalePack, proof.locale_pack_id, "locale_pack_id")
    data, findings = layouts.draw(template.form_kind, template.variant, layouts.Words(template.locale, pack.strings), content, office=ctx.tenant.office_name, heading=await national_heading(ctx), paper=template.paper_format,
                                  reference=reference_of(template, pack, reference), created=as_utc(created), right_to_left=pack.direction == "rtl", office_kh=await khmer_name(ctx))
    if findings:
        raise conflict("TEXT_DOES_NOT_FIT", "This text cannot be printed with the template: " + "; ".join(findings) + ".", "មិនអាចបោះពុម្ពអត្ថបទនេះជាមួយគំរូនេះបានទេ។", {"findings": findings})
    return data, proof


async def _kind_of(ctx: Ctx, letter: Letter) -> str:
    case = await ctx.db.get(Application, letter.application_id) if letter.application_id else None
    return layouts.LETTERS[case.request_kind if case else "NEW"]


def _check_form(template: Template, wanted: str) -> None:
    if template.form_kind != wanted:
        raise unprocessable("WRONG_FORM", f"This document needs a template of the form {wanted}", f"ឯកសារនេះត្រូវការគំរូប្រភេទ {wanted}", [{"field": "template_id"}])


# ─── Certificates ──────────────────────────────────────────────────────────
async def _certificate_create(ctx: Ctx, data: dict) -> None:
    letter, template = await ctx.get(Letter, data["letter_id"], "letter_id"), await ctx.get(Template, data["template_id"], "template_id")
    _check_form(template, await _kind_of(ctx, letter))


async def _sealed(ctx: Ctx, letter: Letter, live: bool = True) -> LetterSnapshot:
    """FR-083: nothing is printed that is not sealed, and nothing that changed since."""
    if live and letter.state not in LIVE:
        raise conflict("LETTER_NOT_ISSUED", f"This letter is {letter.state}.", "លិខិតនេះមិនស្ថិតក្នុងស្ថានភាពបានចេញទេ។", {"state": letter.state})
    snapshot = (await ctx.db.execute(select(LetterSnapshot).where(LetterSnapshot.letter_id == letter.id, LetterSnapshot.state == "SEALED"))).scalars().first()
    if snapshot is None or snapshot.disposed or not snapshot.payload_json:
        raise conflict("LETTER_NOT_SEALED", "The contents of this letter are not sealed, so no certificate can be made.", "ខ្លឹមសារនៃលិខិតនេះមិនទាន់ត្រូវបានបិទត្រាទេ ដូច្នេះមិនអាចបង្កើតវិញ្ញាបនបត្របានទេ។")
    if seal(snapshot.payload_json) != snapshot.digest:
        raise conflict("DIGEST_DIFFERS", "The sealed contents changed. Tell operations.", "ខ្លឹមសារដែលបានបិទត្រាបានផ្លាស់ប្តូរ។ សូមប្រាប់ផ្នែកប្រតិបត្តិការ។")
    if "applicant" not in snapshot.payload_json:
        raise conflict("LEGACY_CONTENTS", "This letter comes from the old database. Its paper original is the certificate.", "លិខិតនេះមកពីមូលដ្ឋានទិន្នន័យចាស់។ ច្បាប់ដើមជាក្រដាសគឺជាវិញ្ញាបនបត្រ។")
    return snapshot


async def _certificate_file(ctx: Ctx, row: Certificate, live: bool = True) -> tuple[bytes, LetterSnapshot, Any]:
    letter, template = await ctx.get(Letter, row.letter_id, "letter_id"), await ctx.get(Template, row.template_id, "template_id")
    snapshot = await _sealed(ctx, letter, live)
    renewal = (await ctx.db.execute(select(Renewal).where(Renewal.application_id == letter.application_id))).scalar_one_or_none() if letter.application_id else None
    data, proof = await _draw(ctx, template, {**snapshot.payload_json, "renews": renewal.old_letter_no if renewal else None}, letter.issued_at or snapshot.created_at, f"{letter.letter_no} · {snapshot.digest[:12]}")
    return data, snapshot, proof


async def _render(ctx: Ctx, row: Certificate, p: dict) -> dict:
    template = await ctx.get(Template, row.template_id, "template_id")
    if template.state != "PUBLISHED":
        raise conflict("TEMPLATE_NOT_PUBLISHED", f"This template is {template.state}. Only a published one may be used.", "គំរូនេះមិនទាន់ត្រូវបានផ្សាយទេ។ អាចប្រើបានតែគំរូដែលបានផ្សាយ។", {"state": template.state})
    data, snapshot, proof = await _certificate_file(ctx, row)
    await keep(row, ctx.tenant.id, data)
    row.snapshot_digest, row.font_digest, row.proof_id, row.state = snapshot.digest, proof.font_digest, proof.id, "RENDERED"
    return {"digest": row.digest, "snapshot_digest": row.snapshot_digest}


register(Resource(
    path="certificates", module="doc", model=Certificate, title="Certificates", ui="UI-DOC-02", api=6, purpose="Render only from a sealed letter and an approved template.",
    label=lambda r: f"{short(r.id)} · {r.digest[:12]}" if r.digest else short(r.id), search=["digest"], patch=False, states=["DRAFT", "RENDERED", "ERASED"], duplicate="DUPLICATE_CERTIFICATE", place=of_letter(Certificate.letter_id),
    find=lambda like: Certificate.letter_id.in_(select(Letter.id).where(Letter.letter_no.ilike(like, escape="\\"))),
    fields=[F("letter_id", "Letter", ref="letters"), F("template_id", "Template", ref="templates", help="LICENCE_LETTER for a new licence, RENEWAL_LETTER for a renewal"), F("digest", "Digest (SHA-256)", required=False, write=False),
            F("snapshot_digest", "Digest of the sealed contents", required=False, write=False, listed=False), F("font_digest", "Font", required=False, write=False, listed=False), F("proof_id", "Signed proof", ref="template-reviews", required=False, write=False, listed=False)],
    before_create=_certificate_create,
    actions=[Action("render", "Make the PDF", _render, states=["DRAFT"], api="API-DOC-010", again=lambda r: {"digest": r.digest, "made_before": True} if r.state == "RENDERED" else None,
                    help="Prints the sealed contents into the template. A second request gives the same file.")]))


# ─── Receipts ──────────────────────────────────────────────────────────────
def _collecting() -> None:
    if not get_settings().COLLECTIONS_ENABLED:
        raise conflict("COLLECTION_DISABLED", "Payments are not collected in this system. Only acknowledgements without an amount are possible.", "ប្រព័ន្ធនេះមិនទទួលការបង់ប្រាក់ទេ។ អាចធ្វើបានតែបង្កាន់ដៃដែលគ្មានចំនួនទឹកប្រាក់។")


async def _amounts(ctx: Ctx, data: dict, kind: str, before: Optional[Receipt] = None) -> None:
    given = data.get("original_amount", before.original_amount if before else None)
    currency = data.get("currency", before.currency if before else None)
    if kind == "ACKNOWLEDGEMENT":       # AC-085
        wrong = [n for n, v in (("original_amount", given), ("currency", currency)) if v not in (None, "")]
        if wrong:
            raise unprocessable("AMOUNT_NOT_ALLOWED", "An acknowledgement has no amount", "បង្កាន់ដៃទទួលពាក្យមិនមានចំនួនទឹកប្រាក់ទេ", [{"field": n} for n in wrong])
        return
    _collecting()
    missing = [n for n, v in (("original_amount", given), ("currency", currency)) if v in (None, "")]
    if missing:
        raise unprocessable("AMOUNT_MISSING", "A payment needs an amount and a currency", "ការបង់ប្រាក់ត្រូវមានចំនួនទឹកប្រាក់ និងរូបិយប័ណ្ណ", [{"field": n} for n in missing])
    rule = await currency_rule_at(ctx.db, currency, utc_now())
    result = quantize(str(given), rule)
    data["original_amount"], data["amount"], data["currency"], data["currency_rule_id"] = Decimal(str(given)), Decimal(result["amount"]), currency, rule.id
    if data["amount"] <= 0:
        raise unprocessable("ERR_VALIDATION_FAILED", "The amount must be more than zero", "ចំនួនទឹកប្រាក់ត្រូវតែធំជាងសូន្យ", [{"field": "original_amount"}])


async def _receipt_create(ctx: Ctx, data: dict) -> None:
    case = await ctx.get(Application, data["application_id"], "application_id")
    if case.submitted_at is None:
        raise conflict("NOT_SUBMITTED", "This application was not submitted yet, so there is nothing to confirm.", "ពាក្យស្នើសុំនេះមិនទាន់ត្រូវបានដាក់នៅឡើយ ដូច្នេះមិនមានអ្វីត្រូវបញ្ជាក់ទេ។", {"state": case.state})
    if data["receipt_kind"] == "ACKNOWLEDGEMENT":
        there = (await ctx.db.execute(select(Receipt).where(Receipt.application_id == case.id, Receipt.receipt_kind == "ACKNOWLEDGEMENT").limit(1))).scalar_one_or_none()
        if there:
            raise conflict("DUPLICATE_RECEIPT", "This application has its acknowledgement already.", "ពាក្យស្នើសុំនេះមានបង្កាន់ដៃទទួលរួចហើយ។", {"reference": str(there.id), "receipt_no": there.receipt_no or None})
    await _amounts(ctx, data, data["receipt_kind"])


async def _receipt_update(ctx: Ctx, row: Receipt, data: dict) -> None:
    await _amounts(ctx, data, row.receipt_kind, row)


async def _record(ctx: Ctx, row: Receipt, p: dict) -> dict:
    """The number is given when the receipt is final, so a draft that is given up leaves no gap."""
    if row.receipt_kind == "PAYMENT":
        _collecting()
    if ctx.db.get_bind().dialect.name == "postgresql":
        await ctx.db.execute(text("select pg_advisory_xact_lock(hashtext(:k))"), {"k": f"receipts:{ctx.tenant.id}"})
    start = f"RC-{ctx.today().year}-"
    last = await ctx.db.scalar(select(Receipt.receipt_no).where(Receipt.receipt_no.startswith(start)).order_by(func.length(Receipt.receipt_no).desc(), Receipt.receipt_no.desc()).limit(1))
    row.receipt_no, row.state = f"{start}{int(last.removeprefix(start)) + 1 if last else 1:05d}", "RECORDED"
    return {"receipt_no": row.receipt_no}


register(Resource(
    path="receipts", module="doc", model=Receipt, title="Receipts", ui="UI-DOC-03", api=11, purpose="Distinguish acknowledgement of filing from proof of payment.",
    label=lambda r: r.receipt_no or short(r.id), search=["receipt_no", "currency"], states=["DRAFT", "RECORDED"], place=of_application(Receipt.application_id),
    fields=[F("application_id", "Application", ref="applications", edit=False), F("receipt_kind", "Kind", options=list(layouts.RECEIPTS), default="ACKNOWLEDGEMENT", max=30, edit=False, help="An acknowledgement confirms the filing. A payment needs approved collection."),
            F("receipt_no", "Receipt number", required=False, write=False), F("original_amount", "Amount as entered", pattern=r"^\d{1,14}(\.\d{1,8})?$", max=30, required=False, listed=False, help="Only for a payment, such as 10.1250"),
            F("currency", "Currency", pattern="^[A-Z]{3}$", max=3, required=False, help="Only for a payment: USD or KHR"), F("amount", "Amount", required=False, write=False), F("currency_rule_id", "Rounding rule", ref="currency-rules", required=False, write=False, listed=False)],
    before_create=_receipt_create, before_update=_receipt_update,
    actions=[Action("record", "Record", _record, states=["DRAFT"], api="API-DOC-015", again=lambda r: {"receipt_no": r.receipt_no, "recorded_before": True} if r.state == "RECORDED" else None, help="Gives the receipt its number. Afterwards it cannot be changed.")]))


# ─── Print jobs ────────────────────────────────────────────────────────────
SOURCES = ("certificate_id", "submission_id", "receipt_id")


def of_job(column=PrintJob.id):
    def condition(villages):
        return column.in_(select(PrintJob.id).where(or_(
            PrintJob.certificate_id.in_(select(Certificate.id).where(of_letter(Certificate.letter_id)(villages))),
            PrintJob.submission_id.in_(select(Submission.id).where(of_application(Submission.application_id)(villages))),
            PrintJob.receipt_id.in_(select(Receipt.id).where(of_application(Receipt.application_id)(villages))))))
    return condition


async def _published(ctx: Ctx, kind: str) -> Template:
    """AC-081: the kind of request selects its layout, in the usual language of the office."""
    language = (await get_system_settings(ctx.db)).default_lang
    found = (await ctx.db.execute(select(Template).where(Template.form_kind == kind, Template.state == "PUBLISHED"))).scalars().all()
    if not found:
        raise conflict("TEMPLATE_NOT_PUBLISHED", f"There is no published template {kind}.", f"មិនមានគំរូ {kind} ដែលបានផ្សាយទេ។", {"form_kind": kind})
    return min(found, key=lambda t: (t.locale != language, t.variant, t.locale))


async def _job_create(ctx: Ctx, data: dict) -> None:
    given = [n for n in SOURCES if data.get(n)]
    if len(given) != 1:
        raise unprocessable("ONE_DOCUMENT", "Choose one document: a certificate, a submission or a receipt", "សូមជ្រើសរើសឯកសារតែមួយ៖ វិញ្ញាបនបត្រ ពាក្យស្នើសុំ ឬបង្កាន់ដៃ", [{"field": n} for n in given or SOURCES])
    if data.get("certificate_id"):
        certificate = await ctx.get(Certificate, data["certificate_id"], "certificate_id")
        if data.get("template_id") not in (None, certificate.template_id):
            raise unprocessable("WRONG_FORM", "The certificate has its own template", "វិញ្ញាបនបត្រមានគំរូរបស់ខ្លួន", [{"field": "template_id"}])
        data["template_id"] = certificate.template_id
        return
    if data.get("submission_id"):
        revision = await ctx.get(Submission, data["submission_id"], "submission_id")
        kind = layouts.REQUESTS[(await ctx.get(Application, revision.application_id, "submission_id")).request_kind]
    else:
        kind = layouts.RECEIPTS[(await ctx.get(Receipt, data["receipt_id"], "receipt_id")).receipt_kind]
    if data.get("template_id"):
        _check_form(await ctx.get(Template, data["template_id"], "template_id"), kind)
    else:
        data["template_id"] = (await _published(ctx, kind)).id


def _home(home: dict[str, Any], tag: str) -> str:
    """House, street and places of the applicant in one line, the smallest place first."""
    house, street = ("ផ្ទះលេខ", "ផ្លូវលេខ") if tag == "kh" else ("House", "Street")
    parts = [f"{house} {home['house_no']}" if home.get("house_no") else "", f"{street} {home['street_no']}" if home.get("street_no") else "", *(p.get(f"name_{tag}") or "" for p in reversed(home.get("path") or []))]
    return ", ".join(filter(None, parts))


async def _predecessor(ctx: Ctx, payload: dict[str, Any]) -> dict[str, Any]:
    """Day and year of the letter that a renewal goes on from, for the formal request (layout C)."""
    known = (payload.get("renewal") or {}).get("predecessor")
    letter = await ctx.db.get(Letter, uuid.UUID(known)) if known else None
    if letter is None:
        return {}
    year = await ctx.db.get(OperationYear, letter.operation_year_id) if letter.operation_year_id else None
    return {"licence_year": year.year_value if year else None, **({"date_kh": format_civil(letter.civil_date, USUAL["km"]), "date_en": format_civil(letter.civil_date, USUAL["en"])} if letter.civil_date else {})}


async def _receipt_content(ctx: Ctx, receipt: Receipt) -> dict[str, Any]:
    case = await ctx.get(Application, receipt.application_id, "application_id")
    person, year = await ctx.get(Customer, case.customer_id, "customer_id"), await ctx.get(OperationYear, case.operation_year_id, "operation_year_id")
    clerk, rule = await ctx.db.get(User, receipt.decided_by), await ctx.db.get(CurrencyRule, receipt.currency_rule_id) if receipt.currency_rule_id else None
    zone: ZoneInfo = ctx.me.zone
    # From the frozen request and not from the records of today, so that the same receipt can be made again (FR-158)
    filed = (await ctx.db.execute(select(Submission).where(Submission.application_id == case.id, Submission.state == "FROZEN", func.coalesce(Submission.decided_at, Submission.created_at) <= receipt.decided_at).order_by(Submission.revision_no.desc()).limit(1))).scalar_one_or_none()
    facts = (filed.payload if filed else None) or {}
    home = ((facts.get("applicant") or {}).get("addresses") or {}).get("current") or {}
    day = as_utc(receipt.decided_at).astimezone(zone).date()
    return {"receipt_no": receipt.receipt_no, "request_kind": case.request_kind, "application": short(case.id), "licence_year": year.year_value, "received_on": str(as_utc(case.submitted_at if receipt.receipt_kind == "ACKNOWLEDGEMENT" else receipt.decided_at).astimezone(zone).date()),
            "received_by_en": clerk.full_name_en if clerk else ctx.tenant.office_name, "received_by_kh": (clerk.full_name_km or clerk.full_name_en) if clerk else ctx.tenant.office_name, "applicant": {n: getattr(person, n) for n in ("family_kh", "given_kh", "family_en", "given_en")},
            "premises": facts.get("premises") or {}, "home_kh": _home(home, "kh"), "home_en": _home(home, "en"), "day_kh": format_civil(day, USUAL["km"]), "day_en": format_civil(day, USUAL["en"]),
            **({"amount": f"{receipt.amount:,.{rule.fraction_digits}f}", "currency": receipt.currency} if rule else {})}


async def _job_file(ctx: Ctx, row: PrintJob, template: Template) -> bytes:
    if row.submission_id:
        revision = await ctx.get(Submission, row.submission_id, "submission_id")
        if revision.state != "FROZEN" or not revision.payload:
            raise conflict("NOT_SUBMITTED", "Only a submitted revision can be printed.", "អាចបោះពុម្ពបានតែកំណែដែលបានដាក់ប៉ុណ្ណោះ។", {"state": revision.state})
        return (await _draw(ctx, template, {**revision.payload, "predecessor": await _predecessor(ctx, revision.payload)}, revision.decided_at or revision.created_at, f"{short(revision.application_id)} · {revision.revision_no} · {revision.digest[:12]}"))[0]
    receipt = await ctx.get(Receipt, row.receipt_id, "receipt_id")
    if receipt.state != "RECORDED":
        raise conflict("NOT_RECORDED", "Record the receipt first.", "សូមកត់ត្រាបង្កាន់ដៃជាមុនសិន។", {"state": receipt.state})
    return (await _draw(ctx, template, await _receipt_content(ctx, receipt), receipt.decided_at, receipt.receipt_no))[0]


async def _document_of(ctx: Ctx, row: PrintJob) -> tuple[str, Any]:
    """What people call this paper, and the condition that finds every job of the same document."""
    if row.certificate_id:
        letter = await ctx.get(Letter, (await ctx.get(Certificate, row.certificate_id, "certificate_id")).letter_id, "letter_id")
        return letter.letter_no, PrintJob.certificate_id.in_(select(Certificate.id).where(Certificate.letter_id == letter.id))
    if row.submission_id:
        revision = await ctx.get(Submission, row.submission_id, "submission_id")
        return f"{short(revision.application_id)}/{revision.revision_no}", PrintJob.submission_id == revision.id
    receipt = await ctx.get(Receipt, row.receipt_id, "receipt_id")
    return receipt.receipt_no, PrintJob.receipt_id == receipt.id


async def _release(ctx: Ctx, row: PrintJob, p: dict) -> dict:
    """FR-087: only an approved version leaves the system, and of each document and language only one original."""
    template = await ctx.get(Template, row.template_id, "template_id")
    if template.state != "PUBLISHED":
        raise conflict("TEMPLATE_NOT_PUBLISHED", f"This template is {template.state}. Only a published one may be used.", "គំរូនេះមិនទាន់ត្រូវបានផ្សាយទេ។ អាចប្រើបានតែគំរូដែលបានផ្សាយ។", {"state": template.state})
    if row.certificate_id:
        certificate = await ctx.get(Certificate, row.certificate_id, "certificate_id")
        letter = (await ctx.db.execute(select(Letter).where(Letter.id == certificate.letter_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
        if letter.state not in LIVE:
            raise conflict("LETTER_NOT_ISSUED", f"This letter is {letter.state}.", "លិខិតនេះមិនស្ថិតក្នុងស្ថានភាពបានចេញទេ។", {"state": letter.state})
        if certificate.state != "RENDERED":
            raise conflict("NOT_RENDERED", "Make the PDF of the certificate first.", "សូមបង្កើត PDF នៃវិញ្ញាបនបត្រជាមុនសិន។", {"state": certificate.state})
        await stored(certificate)
    name, same = await _document_of(ctx, row)
    other = (await ctx.db.execute(select(PrintJob).join(Template, Template.id == PrintJob.template_id).where(same, PrintJob.id != row.id, PrintJob.state.in_(["RELEASED", "PRINTED"]), Template.locale == template.locale).limit(1))).scalar_one_or_none()
    if other:
        raise conflict("ORIGINAL_EXISTS", "This document has its original in this language already. Ask for a reprint.", "ឯកសារនេះមានច្បាប់ដើមជាភាសានេះរួចហើយ។ សូមស្នើសុំបោះពុម្ពឡើងវិញ។", {"reference": str(other.id)})
    if row.certificate_id:
        row.object_key, row.storage, row.digest = certificate.object_key, certificate.storage, certificate.digest
    else:
        await keep(row, ctx.tenant.id, await _job_file(ctx, row, template))
    row.state = "RELEASED"
    return {"document": name, "copies": row.copies, "digest": row.digest}


async def replay_jobs(ctx: Ctx) -> dict[str, Any]:
    """FR-158: after a restore every released job gets its file again, under the same record. The digest proves that it is the same original."""
    done, problems = 0, []
    for row in (await ctx.db.execute(select(PrintJob).where(PrintJob.state.in_(["RELEASED", "PRINTED"])).order_by(PrintJob.created_at))).scalars().all():
        try:
            await stored(row)
            continue
        except Exception:
            wanted = row.digest
        try:
            template = await ctx.get(Template, row.template_id, "template_id")
            owner = await ctx.get(Certificate, row.certificate_id, "certificate_id") if row.certificate_id else row
            data = (await _certificate_file(ctx, owner, live=False))[0] if row.certificate_id else await _job_file(ctx, row, template)
            if file_digest(data) != wanted:
                raise ValueError("another file")
            await keep(owner, ctx.tenant.id, data)
            row.object_key, row.storage, done = owner.object_key, owner.storage, done + 1
        except Exception:
            row.digest = wanted
            problems.append(str(row.id))
    return {"replayed": done, "problems": problems}


async def _job_extra(ctx: Ctx, row: PrintJob) -> dict:
    copies = (await ctx.db.execute(select(Reprint).where(Reprint.print_job_id == row.id, Reprint.state == "APPROVED").order_by(Reprint.copy_no))).scalars().all()
    return {"document": (await _document_of(ctx, row))[0], "marked_copies": [{"copy_no": r.copy_no, "reason": r.reason, "requested_by": r.requested_by, "printed_at": as_utc(r.printed_at).isoformat() if r.printed_at else None} for r in copies]}


register(Resource(
    path="print-jobs", module="doc", model=PrintJob, title="Print jobs", ui="UI-DOC-04", api=16, purpose="Restrict printing to approved versions and record copy count.",
    label=lambda r: f"{short(r.id)} · {r.copies}×", search=["digest"], states=["DRAFT", "RELEASED", "PRINTED", "ERASED"], duplicate="DUPLICATE_PRINT_JOB", place=of_job(),
    find=lambda like: or_(PrintJob.certificate_id.in_(select(Certificate.id).join(Letter, Letter.id == Certificate.letter_id).where(Letter.letter_no.ilike(like, escape="\\"))), PrintJob.receipt_id.in_(select(Receipt.id).where(Receipt.receipt_no.ilike(like, escape="\\")))),
    fields=[F("certificate_id", "Certificate", ref="certificates", required=False, edit=False, help="Choose one: a certificate, a submission or a receipt"), F("submission_id", "Submission", ref="submissions", required=False, edit=False, help="Prints the request form for the signature of the applicant"),
            F("receipt_id", "Receipt", ref="receipts", required=False, edit=False), F("template_id", "Template", ref="templates", required=False, edit=False, help="Empty: the published template that belongs to the document"),
            F("copies", "Copies", "int", default=1, min=1, help="Originals that leave the printer together"), F("printed_at", "Printed", "time", required=False, write=False), F("digest", "Digest (SHA-256)", required=False, write=False, listed=False)],
    before_create=_job_create, extra=_job_extra,
    actions=[Action("release", "Release for printing", _release, states=["DRAFT"], api="API-DOC-020", again=lambda r: {"digest": r.digest, "copies": r.copies, "released_before": True} if r.state in ("RELEASED", "PRINTED") else None,
                    help="Then open the original and print it at 100%. Every later print is a marked copy.")]))


# ─── Reprints ──────────────────────────────────────────────────────────────
async def _reprint_create(ctx: Ctx, data: dict) -> None:
    job = await ctx.get(PrintJob, data["print_job_id"], "print_job_id")
    if job.state != "PRINTED":
        raise conflict("ORIGINAL_NOT_PRINTED", "The original of this job was not printed yet, so there is nothing to print again.", "ច្បាប់ដើមនៃការងារនេះមិនទាន់ត្រូវបានបោះពុម្ពនៅឡើយ។", {"state": job.state})
    data["requested_by"] = ctx.me.username


async def _approve(ctx: Ctx, row: Reprint, p: dict) -> dict:
    """FR-089. The copy comes from the stored original, so it stays possible when a template or a language was withdrawn (RK-08)."""
    job = (await ctx.db.execute(select(PrintJob).where(PrintJob.id == row.print_job_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    original, now = await stored(job), utc_now()
    row.copy_no = (await ctx.db.scalar(select(func.max(Reprint.copy_no)).where(Reprint.print_job_id == job.id)) or 0) + 1
    name = (await _document_of(ctx, job))[0]
    letter = await ctx.get(Letter, (await ctx.get(Certificate, job.certificate_id, "certificate_id")).letter_id, "letter_id") if job.certificate_id else None
    note = " · ".join(filter(None, [f"COPY {row.copy_no} of {name}", letter.state if letter and letter.state not in LIVE else None, f"original {job.digest[:12]} of {as_utc(job.printed_at).astimezone(ctx.me.zone):%Y-%m-%d}", f"copied {ctx.today()}"]))
    await keep(row, ctx.tenant.id, layouts.marked(original, COPY, note, now))
    row.state = "APPROVED"
    return {"copy_no": row.copy_no, "original": str(job.id), "original_digest": job.digest, "reason": row.reason, "copies": row.copies}


register(Resource(
    path="reprints", module="doc", model=Reprint, title="Reprints", ui="UI-DOC-05", api=21, purpose="Require a reason and mark duplicate copies visibly.",
    label=lambda r: f"{short(r.id)} · {r.copy_no}" if r.copy_no else short(r.id), search=["reason", "requested_by"], states=["DRAFT", "APPROVED", "ERASED"], place=of_job(Reprint.print_job_id),
    fields=[F("print_job_id", "Print job", ref="print-jobs", edit=False), F("reason", "Reason", "long", help="Why the first print is not enough, such as lost or damaged"), F("requested_by", "Requested by", write=False), F("copies", "Copies", "int", default=1, min=1),
            F("copy_no", "Copy number", "int", required=False, write=False), F("printed_at", "Printed", "time", required=False, write=False), F("digest", "Digest (SHA-256)", required=False, write=False, listed=False)],
    before_create=_reprint_create,
    actions=[Action("approve", "Approve", _approve, states=["DRAFT"], api="API-DOC-025", again=lambda r: {"copy_no": r.copy_no, "approved_before": True} if r.state == "APPROVED" else None, help="Makes a copy of the stored original with COPY across the page.")]))


# ─── What a letter shows (NFR-38) ──────────────────────────────────────────
async def _papers(ctx: Ctx, letter: Letter) -> dict[str, Any]:
    out = []
    for certificate, template in (await ctx.db.execute(select(Certificate, Template).join(Template, Template.id == Certificate.template_id).where(Certificate.letter_id == letter.id).order_by(Certificate.created_at))).all():
        job = (await ctx.db.execute(select(PrintJob).where(PrintJob.certificate_id == certificate.id))).scalar_one_or_none()
        marked = await ctx.db.scalar(select(func.count(Reprint.id)).where(Reprint.print_job_id == job.id, Reprint.state == "APPROVED")) if job else 0
        out.append({"language": template.locale, "variant": template.variant, "state": job.state if job else certificate.state, "printed_at": as_utc(job.printed_at).isoformat() if job and job.printed_at else None, "copies": job.copies if job else 0, "marked_copies": marked})
    return {"certificates": out} if out else {}


letters.MORE_ABOUT_LETTER.append(_papers)

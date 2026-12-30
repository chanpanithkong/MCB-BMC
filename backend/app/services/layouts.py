"""The printed documents (M09, SRS Appendix K). One function draws every form, so that the signed proof shows the real page.

A layout is approved by a signed proof (FR-139). When a line of this file changes a page, the proof no longer matches and a new one has to
be signed before anything is printed with it."""
import io
from datetime import datetime
from typing import Any, Optional

from pypdf import PdfReader, PdfWriter

from app.services import office_layouts
from app.services.documents import missing_glyphs, new_pdf

LETTERS, REQUESTS = {"NEW": "LICENCE_LETTER", "RENEWAL": "RENEWAL_LETTER"}, {"NEW": "NEW_REQUEST", "RENEWAL": "RENEWAL_REQUEST"}
RECEIPTS = {"ACKNOWLEDGEMENT": "ACKNOWLEDGEMENT", "PAYMENT": "PAYMENT_RECEIPT"}
FORMS = {
    "LICENCE_LETTER": "Money changer business licence", "RENEWAL_LETTER": "Money changer business licence renewal",
    "NEW_REQUEST": "Request for a new money changer licence", "RENEWAL_REQUEST": "Request to renew a money changer licence",
    "ACKNOWLEDGEMENT": "Acknowledgement of a filed application", "PAYMENT_RECEIPT": "Payment receipt",
}
VARIANTS = ["A", "B", "C"]     # A: whole page with frame and heading. B: for paper with a printed letterhead. C: the pages of the old Access database
KHMER = {
    "Money changer business licence": "លិខិតអនុញ្ញាតអាជីវកម្មប្តូរប្រាក់", "Money changer business licence renewal": "លិខិតបន្តអាជីវកម្មប្តូរប្រាក់",
    "Request for a new money changer licence": "ពាក្យស្នើសុំអាជ្ញាបណ្ណប្តូរប្រាក់ថ្មី", "Request to renew a money changer licence": "ពាក្យស្នើសុំបន្តអាជ្ញាបណ្ណប្តូរប្រាក់",
    "Acknowledgement of a filed application": "បង្កាន់ដៃទទួលពាក្យស្នើសុំ", "Payment receipt": "បង្កាន់ដៃបង់ប្រាក់",
    "Kingdom of Cambodia": "ព្រះរាជាណាចក្រកម្ពុជា", "Nation Religion King": "ជាតិ សាសនា ព្រះមហាក្សត្រ",
    "Letter number": "លេខលិខិត", "Licence holder": "ម្ចាស់អាជ្ញាបណ្ណ", "Applicant": "អ្នកស្នើសុំ", "Trading name": "ឈ្មោះពាណិជ្ជកម្ម", "Stall number": "លេខតូប",
    "Premises": "ទីតាំងអាជីវកម្ម", "Licence year": "ឆ្នាំអាជ្ញាបណ្ណ", "Date of issue": "ថ្ងៃចេញលិខិត", "Renews letter number": "បន្តពីលិខិតលេខ",
    "Date of birth": "ថ្ងៃខែឆ្នាំកំណើត", "Nationality": "សញ្ជាតិ", "Telephone": "លេខទូរស័ព្ទ", "Verified letter of the year before": "លិខិតឆ្នាំមុនដែលបានផ្ទៀងផ្ទាត់",
    "Changed since that letter": "ព័ត៌មានដែលបានផ្លាស់ប្តូរពីលិខិតនោះ", "Receipt number": "លេខបង្កាន់ដៃ", "Application": "ពាក្យស្នើសុំ", "Received on": "ថ្ងៃទទួល", "Amount": "ចំនួនទឹកប្រាក់",
    "Received by": "អ្នកទទួល", "This confirms that the application was received. It is no proof of payment.": "បង្កាន់ដៃនេះបញ្ជាក់ថាបានទទួលពាក្យស្នើសុំ។ វាមិនមែនជាភស្តុតាងនៃការបង់ប្រាក់ទេ។",
    "Signature and seal": "ហត្ថលេខា និងត្រា", "Signature of the applicant": "ហត្ថលេខាអ្នកស្នើសុំ", "Signature": "ហត្ថលេខា", "None": "គ្មាន", "New": "ថ្មី", "Renewal": "បន្ត",
}
SIGNED_BY = {"LICENCE_LETTER": "Signature and seal", "RENEWAL_LETTER": "Signature and seal", "NEW_REQUEST": "Signature of the applicant", "RENEWAL_REQUEST": "Signature of the applicant"}


class Words:
    """Captions of one language. A locale pack fills other languages and may replace a caption."""

    def __init__(self, lang: str, strings: Optional[dict[str, str]] = None):
        self.lang, self.strings, self.missing = lang, strings or {}, []

    def __call__(self, text: str) -> str:
        found = self.strings.get(text) or (text if self.lang == "en" else KHMER.get(text) if self.lang == "km" else None)
        if not found:
            self.missing.append(text)
        return found or text


SMALL = 8                               # so many lines are set in small type
Line = tuple[str, str, str, int]       # caption, value, value in the other language, lines there is room for


def _names(person: dict[str, Any], lang: str) -> tuple[str, str]:
    def one(tag: str) -> str:
        return person.get(f"name_{tag}") or " ".join(filter(None, [person.get(f"family_{tag}"), person.get(f"given_{tag}")]))
    return (one("kh"), one("en")) if lang == "km" else (one("en"), one("kh"))


def _pair(data: dict[str, Any], stem: str, lang: str) -> tuple[str, str]:
    km, en = data.get(f"{stem}_kh") or "", data.get(f"{stem}_en") or ""
    return (km, en) if lang == "km" else (en, km)


def _stall(premises: dict[str, Any], lang: str) -> tuple[str, str]:
    """BR-SIT-02: 007 stands in the English layout and ០០៧ in the Khmer one."""
    numbers = premises.get("stall_numbers") or {}
    return numbers.get(lang) or numbers.get("en") or numbers.get("km") or "", ""


def lines_of(kind: str, content: dict[str, Any], w: Words) -> list[Line]:
    lang, premises, person = w.lang, content.get("premises") or {}, content.get("applicant") or {}
    if kind in LETTERS.values():
        before = [(w("Renews letter number"), content["renews"], "", 1)] if kind == "RENEWAL_LETTER" and content.get("renews") else []
        return [(w("Licence holder"), *_names(person, lang), 2), (w("Trading name"), premises.get("trading_name") or "", "", 2), (w("Stall number"), *_stall(premises, lang), 1), (w("Premises"), *_pair(content, "description", lang), 4),
                (w("Licence year"), content["licence_year"], "", 1), *before, (w("Date of issue"), *_pair(content, "date", lang), 1)]
    if kind in REQUESTS.values():
        rows = [(w("Applicant"), *_names(person, lang), 2), (" · ".join([w("Date of birth"), w("Nationality"), w("Telephone")]), " · ".join(str(person.get(n) or "—") for n in ("dob", "nationality", "phone")), "", 2),
                (w("Trading name"), premises.get("trading_name") or "", "", 2), (" · ".join([w("Stall number"), w("Licence year")]), " · ".join([_stall(premises, lang)[0] or "—", content["request"]["licence_year"]]), "", 1), (w("Premises"), *_pair(premises, "address_line", lang), 4)]
        if kind == "RENEWAL_REQUEST":       # the request on an old licence; the form for a new one has no earlier number
            old = content.get("renewal") or {}
            changed = "\n".join(f"{c['prior_value'] or '—'} » {c['proposed_value'] or '—'}" for c in old.get("changes") or []) or w("None")
            rows += [(w("Verified letter of the year before"), old.get("old_letter_no") or "", "", 1), (w("Changed since that letter"), changed, "", SMALL)]
        return rows
    rows = [(w("Receipt number"), content["receipt_no"], "", 1), (w("Applicant"), *_names(person, lang), 2), (w("Application"), f"{w('Renewal' if content['request_kind'] == 'RENEWAL' else 'New')} · {content['application']}", "", 1),
            (w("Licence year"), content["licence_year"], "", 1), (w("Received on"), content["received_on"], "", 1), (w("Received by"), _pair(content, "received_by", lang)[0], "", 1)]
    if kind == "PAYMENT_RECEIPT":
        rows.insert(3, (w("Amount"), f"{content['amount']} {content['currency']}", "", 1))
    return rows


def draw(kind: str, variant: str, w: Words, content: dict[str, Any], *, office: str, heading: bool, paper: str, reference: str, created: datetime, right_to_left: bool = False, office_kh: str = "") -> tuple[bytes, list[str]]:
    """The page and what is wrong with it: missing letters, missing captions, text that does not fit. Only a page without findings may be used."""
    if variant == "C":
        return office_layouts.draw(kind, w.lang, content, office={"en": office, "km": office_kh or office}, paper=paper, reference=reference, created=created, title=FORMS[kind])
    pdf = new_pdf(created, paper=paper)
    pdf.set_auto_page_break(False)
    pdf.add_page()
    findings: list[str] = []
    width, side = pdf.w - 50, "R" if right_to_left else "L"
    shown: list[str] = []

    def write(text: str, size: float, height: float, room: int, *, bold: bool = False, align: str = "", x: float = 25, w_: float = 0, caption: str = "", grey: bool = False) -> None:
        if not text:
            return
        shown.append(text)
        pdf.set_font("main", "B" if bold else "", size)
        pdf.set_text_color(*((90, 90, 90) if grey else (0, 0, 0)))
        pdf.set_x(x)
        lines = pdf.multi_cell(w_ or width, height, text, align="L", dry_run=True, output="LINES")
        if len(lines) > room:
            findings.append(f"{caption or text[:40]}: needs {len(lines)} lines, there is room for {room}")
        if max((pdf.get_string_width(line) for line in lines), default=0) > (w_ or width):
            findings.append(f"{caption or text[:40]}: wider than the print area")
        pdf.multi_cell(w_ or width, height, text, align=align or side, new_x="LMARGIN", new_y="NEXT")

    if variant == "A":
        pdf.set_draw_color(60, 90, 80)
        pdf.set_line_width(0.8)
        pdf.rect(10, 10, pdf.w - 20, pdf.h - 20)
        pdf.set_line_width(0.2)
        pdf.rect(12, 12, pdf.w - 24, pdf.h - 24)
        pdf.set_y(18)
        if heading:
            write(w("Kingdom of Cambodia"), 13, 8, 1, bold=True, align="C")
            write(w("Nation Religion King"), 11, 7, 1, align="C")
            pdf.ln(2)
        write(office, 11, 6.5, 2, bold=True)
    else:
        pdf.set_y(60)
    if kind in LETTERS.values():
        write(f"{w('Letter number')}: {content['letter_no']}", 11, 7, 1)
    pdf.ln(4)
    write(w(FORMS[kind]), 17, 10, 2, bold=True, align="C")
    if w.lang in ("km", "en"):
        write(FORMS[kind] if w.lang == "km" else KHMER[FORMS[kind]], 11, 7, 2, align="C", grey=True)
    pdf.ln(4)
    for caption, value, other, room in lines_of(kind, content, w):
        write(caption, 9, 5.5, 1, grey=True)
        write(str(value), *((9, 5) if room == SMALL else (12.5, 7.5)), room, caption=caption)
        write(str(other), 10.5, 6.5, room, caption=caption, grey=True)
        pdf.ln(1.5)
    if kind == "ACKNOWLEDGEMENT":
        pdf.ln(2)
        write(w("This confirms that the application was received. It is no proof of payment."), 10, 6.5, 3)
    if pdf.get_y() > pdf.h - 68:       # below that line there is space for signature and seal
        findings.append("The page is too short for its contents")
    pdf.set_y(pdf.h - 66)
    write(w(SIGNED_BY.get(kind, "Signature")), 10.5, 7, 1, align="C", x=pdf.w - 95, w_=70)
    pdf.set_y(pdf.h - 21)
    write(reference, 7, 4, 2, align="C", grey=True)
    findings += [f"No text for “{t}” in {w.lang}" for t in dict.fromkeys(w.missing)]
    findings += [f"No glyph for {c} (U+{ord(c):04X})" for c in missing_glyphs("".join(shown))]
    pdf.set_title(FORMS[kind])
    pdf.set_subject(reference)
    return bytes(pdf.output()), findings


def sample(kind: str, name: str, address: str) -> dict[str, Any]:
    """The contents of a proof: every field at its longest."""
    person = {f"{part}_{tag}": name if part == "family" else "" for tag in ("kh", "en") for part in ("family", "given")} | {"dob": "2000-12-31", "nationality": "Cambodian", "phone": "+855 12 345 678 999"}
    premises = {"trading_name": name, "stall_numbers": {"en": "B-0007", "km": "ខ-០០០៧"}, "address_line_kh": address, "address_line_en": address,
                "path": [{"code": "01", "name_kh": "បន្ទាយមានជ័យ", "name_en": "Banteay Meanchey"}]}
    return {"letter_no": "KH-000007", "licence_year": "2027", "renews": "KH-000006", "date_en": "28 September 2027", "date_kh": "ថ្ងៃទី ២៨ ខែ កញ្ញា ឆ្នាំ ២០២៧", "description_en": address, "description_kh": address, "applicant": person, "premises": premises,
            "request": {"licence_year": "2027"}, "renewal": {"old_letter_no": "KH-000006", "changes": [{"prior_value": address, "proposed_value": address}] * 2},
            "predecessor": {"licence_year": "2026", "date_en": "28 September 2026", "date_kh": "ថ្ងៃទី ២៨ ខែ កញ្ញា ឆ្នាំ ២០២៦"}, "home_kh": address, "home_en": address, "day_en": "28 September 2027", "day_kh": "ថ្ងៃទី ២៨ ខែ កញ្ញា ឆ្នាំ ២០២៧",
            "receipt_no": "RC-2027-00007", "request_kind": "RENEWAL", "application": "#00000000", "received_on": "2027-09-28", "received_by_kh": name, "received_by_en": name, "amount": "100,000,000.00", "currency": "KHR"}


def marked(data: bytes, words: str, note: str, created: datetime) -> bytes:
    """The stored original with a mark across every page: a copy shows exactly what the original showed (FR-089)."""
    writer = PdfWriter(clone_from=io.BytesIO(data))
    for page in writer.pages:
        size = (float(page.mediabox.width) * 25.4 / 72, float(page.mediabox.height) * 25.4 / 72)
        over = new_pdf(created, paper=size)
        over.set_auto_page_break(False)
        over.add_page()
        over.set_text_color(200, 40, 40)
        over.set_font("main", "B", 9)
        over.set_xy(12, 4)
        over.cell(over.w - 24, 5, note, align="C")
        over.set_font("main", "B", 54)
        with over.local_context(fill_opacity=0.22), over.rotation(40, over.w / 2, over.h / 2):
            over.set_xy(0, over.h / 2 - 15)
            over.cell(over.w, 30, words, align="C")
        page.merge_page(PdfReader(io.BytesIO(bytes(over.output()))).pages[0])
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()

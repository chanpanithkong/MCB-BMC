"""Layout C: the pages that the office printed from its Access database (Appendix K), with its own wording.

rptcertificates -> licence, Khmer and English side by side · rptrequestlicensenew and rptrequestlicenseold -> the two formal requests · rptreceipts -> receipt in two halves.

Different from the old pages: the name of the office comes from the settings, spelling mistakes are corrected ("counduct", "sever"), the amount comes from
the recorded payment instead of a fixed 35,000 riel, and the day of the lunar calendar is a dotted line, because the system does not calculate it."""
from datetime import datetime
from typing import Any

from app.services.documents import missing_glyphs, new_pdf

DIGITS = str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")
LUNAR = "ថ្ងៃ.................... ខែ............... ឆ្នាំ............... ព.ស. ........"
Z = "\u200b"          # a line may end here; Khmer has no spaces between words
PRAKAS = {"km": f"ប្រកាស{Z}លេខ ធ៩-០៩-២៣០ ប្រ.ក ចុះថ្ងៃទី ១៩ ខែ តុលា ឆ្នាំ ២០០៩ ស្ដីពី{Z}ការផ្ដល់{Z}លិខិត{Z}អនុញ្ញាត សម្រាប់{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់",
          "en": "Prakas No. Thor 9-09-230 Pro.Kor of 19 October 2009 on the licensing of money changers"}
ONES = ["", "មួយ", "ពីរ", "បី", "បួន", "ប្រាំ", "ប្រាំមួយ", "ប្រាំពីរ", "ប្រាំបី", "ប្រាំបួន"]
TENS = ["", "ដប់", "ម្ភៃ", "សាមសិប", "សែសិប", "ហាសិប", "ហុកសិប", "ចិតសិប", "ប៉ែតសិប", "កៅសិប"]


def in_khmer_words(number: int) -> str:
    """35000 -> សាមសិបប្រាំពាន់, counted in thousands as on the old receipt."""
    if number == 0:
        return "សូន្យ"
    parts = []
    for size, name in ((1_000_000_000, "ប៊ីលាន"), (1_000_000, "លាន"), (1000, "ពាន់"), (1, "")):
        group, number = divmod(number, size)
        if group:
            hundreds, rest = divmod(group, 100)
            parts.append((ONES[hundreds] + "រយ" if hundreds else "") + TENS[rest // 10] + ONES[rest % 10] + name)
    return "".join(parts)


def number_text(number: Any) -> str:
    text = str(number or "")
    return text.zfill(3) if text.isdigit() else text


class Page:
    """Text in boxes. Whatever does not fit is a finding, and a page with findings is never printed."""

    def __init__(self, created: datetime, paper: str, landscape: bool):
        self.pdf, self.findings, self.shown = new_pdf(created, "L" if landscape else "P", paper), [], []
        self.pdf.set_auto_page_break(False)
        self.pdf.add_page()

    def put(self, x: float, y: float, width: float, text: str, size: float = 11, lead: float = 7.5, room: int = 1, *, bold: bool = False, align: str = "L", indent: str = "") -> float:
        if not text:
            return y
        self.shown.append(text)
        self.pdf.set_font("main", "B" if bold else "", size)
        self.pdf.set_xy(x, y)
        lines = self.pdf.multi_cell(width, lead, indent + text, align="L", dry_run=True, output="LINES")
        if len(lines) > room:
            self.findings.append(f"{text[:40]}: needs {len(lines)} lines, there is room for {room}")
        if max((self.pdf.get_string_width(line) for line in lines), default=0) > width:
            self.findings.append(f"{text[:40]}: wider than the print area")
        self.pdf.multi_cell(width, lead, indent + text, align=align)
        return y + lead * len(lines)

    def fitting(self, width: float, height: float, columns: list[list[str]]) -> tuple[float, float]:
        """The largest text size at which every column fits; long addresses need a smaller one."""
        for size, lead in ((11, 7.5), (10, 6.8), (9, 6.1)):
            self.pdf.set_font("main", "", size)
            if all(lead * sum(len(self.pdf.multi_cell(width, lead, text, dry_run=True, output="LINES")) for text in column) <= height for column in columns):
                break
        return size, lead

    def below(self, y: float, limit: float) -> None:
        if y > limit:
            self.findings.append("The page is too short for its contents")

    def done(self, title: str, reference: str) -> tuple[bytes, list[str]]:
        self.pdf.set_text_color(90, 90, 90)
        self.put(15, self.pdf.h - 10, self.pdf.w - 30, reference, 6.5, 3.5, 2, align="C")
        self.findings += [f"No glyph for {c} (U+{ord(c):04X})" for c in missing_glyphs("".join(self.shown))]
        self.pdf.set_title(title)
        self.pdf.set_subject(reference)
        return bytes(self.pdf.output()), self.findings


def _province(premises: dict[str, Any], lang: str) -> str:
    path = premises.get("path") or []
    return (path[0].get("name_kh" if lang == "km" else "name_en") or "") if path else ""


def _name(person: dict[str, Any], tag: str) -> str:
    return person.get(f"name_{tag}") or " ".join(filter(None, [person.get(f"family_{tag}"), person.get(f"given_{tag}")]))


def _place(premises: dict[str, Any], address: str, lang: str) -> str:
    """Stall and address; most addresses begin with the stall already."""
    numbers = premises.get("stall_numbers") or {}
    stall = numbers.get(lang) or ""
    return address if not stall or stall in (address or "") else ", ".join(filter(None, [stall, address]))


def _dated(place: str, day: str) -> str:
    return ", ".join(filter(None, [place, day]))


def licence(page: Page, content: dict[str, Any], office: dict[str, str]) -> None:
    person, premises, year = content.get("applicant") or {}, content.get("premises") or {}, content["licence_year"]
    left, right, wide, far = 24, page.pdf.w - 126, 102, 268
    page.put(left, 16, wide, office["km"], 12.5, 8, 2, bold=True, align="C")
    page.put(right, 16, wide, office["en"], 12.5, 8, 2, bold=True, align="C")
    page.put(left, 33, wide, f"លេខ : {number_text(content['letter_no']).translate(DIGITS)}")
    page.put(right, 33, wide, f"No. {number_text(content['letter_no'])}")
    for at, (km, en) in enumerate((("លិខិតអនុញ្ញាត", "MONEY CHANGER"), ("ឱ្យប្រកបអាជីវកម្មប្ដូរប្រាក់", "LICENSE"))):
        page.put(left, 46 + 8 * at, wide, km, 14, 8, bold=True, align="C")
        page.put(right, 46 + 8 * at, wide, en, 14, 8, bold=True, align="C")
    km_name, en_name = f"អនុញ្ញាតឱ្យឈ្មោះ {_name(person, 'kh')}", f"{_name(person, 'en')} is hereby licensed"
    km_place = f"ដើម្បី{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់{Z}នៅទីតាំង {_place(premises, content.get('description_kh') or '', 'km')}"
    en_place = f"to conduct foreign exchange transactions at booth {_place(premises, content.get('description_en') or '', 'en')}"
    km_law = f"អ្នកកាន់{Z}លិខិត{Z}អនុញ្ញាត{Z}ត្រូវ{Z}គោរព{Z}យ៉ាង{Z}ម៉ឺងម៉ាត់ តាម{Z}ច្បាប់ និង{Z}បទបញ្ជា{Z}ស្ដីពី{Z}ការ{Z}គ្រប់គ្រង{Z}ការ{Z}ប្ដូរប្រាក់។"
    en_law = "The license holder shall respect the law and regulations governing foreign exchange transactions in Cambodia."
    size, lead = page.fitting(wide, 55, [[km_name, km_place, km_law], [en_name, en_place, en_law]])
    y = page.put(left, 66, wide, km_name, size, lead, 9)
    y = page.put(left, y, wide, km_place, size, lead, 9)
    page.below(page.put(left, y, wide, km_law, size, lead, 9), 121.1)
    y = page.put(right, 66, wide, en_name, size, lead, 9)
    y = page.put(right, y, wide, en_place, size, lead, 9)
    page.below(page.put(right, y, wide, en_law, size, lead, 9), 121.1)
    middle = (left + wide + right) / 2 - 20
    for at, words in enumerate(("តប.ទេសាភិបាល", "នាយកធនាគារ", "DIRECTOR")):       # signature and seal below
        page.put(middle, 100 + 7 * at, 40, words, 11, 7, bold=at == 0, align="C")
    page.put(left, 122, wide, LUNAR, 9.5)
    page.put(left, 129.5, wide, _dated(_province(premises, "km"), content.get("date_kh") or ""), 10.5)
    page.put(left, 137, wide, "លិខិតអនុញ្ញាតនេះមានសុពលភាព", 10.5)
    page.put(left, 144.5, wide, f"រហូតដល់ថ្ងៃទី ៣១ ខែ ធ្នូ ឆ្នាំ {str(year).translate(DIGITS)}", 10.5)
    page.put(right, 129.5, wide, _dated(_province(premises, "en"), content.get("date_en") or ""), 10.5, align="R")
    page.put(right, 144.5, wide, f"This license is valid until 31 December {year}", 10.5, align="R")
    page.put(14, 157, far, f"លិខិតអនុញ្ញាតនេះ{Z}ត្រូវតាំងបង្ហាញ{Z}សាធារណជន{Z}គ្រប់ពេលវេលា។ រាល់ការប្រព្រឹត្តល្មើស {Z}នឹងត្រូវ{Z}ផ្ដន្ទាទោស{Z}តាមច្បាប់។", 10, 7, align="C")
    page.put(14, 164.5, far, "This license must be displayed in prominent view of the public. Failure to do so shall carry severe penalties.", 10, 7, align="C")


def request(page: Page, content: dict[str, Any], office: dict[str, str], lang: str, renewal: bool) -> None:
    km = lang == "km"
    person, premises, old = content.get("applicant") or {}, content.get("premises") or {}, content.get("renewal") or {}
    before, wide, name = content.get("predecessor") or {}, page.pdf.w - 50, office[lang]
    address = _place(premises, premises.get(f"address_line_{'kh' if km else 'en'}") or "", lang)
    shop, number = premises.get("trading_name") or "", number_text(old.get("old_letter_no"))
    page.put(25, 16, wide, "ព្រះរាជាណាចក្រកម្ពុជា" if km else "Kingdom of Cambodia", 14, 9, bold=True, align="C")
    page.put(25, 25, wide, "ជាតិ សាសនា ព្រះមហាក្សត្រ" if km else "Nation Religion King", 11.5, 8, align="C")
    y = page.put(25, 41, wide, "សូមគោរពជូន" if km else "To", 12.5, 8.5, bold=True, align="C")
    y = page.put(25, y, wide, f"លោកស្រីនាយិកា {name}" if km else f"The Director, {name}", 12, 8.5, 2, bold=True, align="C") + 4
    if km:
        number = number.translate(DIGITS)
        dated = f" {before['date_kh']}" if before.get("date_kh") else ""
        greeting = f"តបតាម{Z}កម្មវត្ថុ និង{Z}យោង{Z}ខាងលើ ខ្ញុំបាទ/នាងខ្ញុំ សូម{Z}ជម្រាបជូន លោកស្រីនាយិកា {name} មេត្តា{Z}ជ្រាបថា"
        if renewal:
            subject, reference = f"សំណើសុំ{Z}បន្ត{Z}សុពលភាព{Z}លិខិត{Z}អនុញ្ញាត{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់ ។", f"លិខិត{Z}អនុញ្ញាត{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់ លេខ {number}{dated} ។"
            until = f" មាន{Z}សុពលភាព{Z}ត្រឹម ថ្ងៃទី ៣១ ខែ ធ្នូ ឆ្នាំ {str(before['licence_year']).translate(DIGITS)}" if before.get("licence_year") else ""
            body = [f"{greeting} លិខិត{Z}អនុញ្ញាត{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់{Z}របស់ ខ្ញុំបាទ/នាងខ្ញុំ លេខ {number}{dated}{until} ។ ដើម្បី{Z}អនុវត្ត{Z}ស្របតាម {PRAKAS['km']} ខ្ញុំបាទ/នាងខ្ញុំ សូម{Z}ស្នើសុំ{Z}បន្ត{Z}សុពលភាព{Z}លិខិត{Z}អនុញ្ញាត{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់ ចំនួន ០១ ឆ្នាំ បន្តទៀត ។"]
            decide = f"សម្រេច{Z}បន្ត{Z}សុពលភាព{Z}លិខិត{Z}អនុញ្ញាត"
        else:
            subject, reference = f"សំណើសុំ{Z}លិខិត{Z}អនុញ្ញាត{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់ ។", PRAKAS["km"] + " ។"
            body = [f"{greeting} ខ្ញុំបាទ/នាងខ្ញុំ សូម{Z}ស្នើសុំ{Z}លិខិត{Z}អនុញ្ញាត{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់ មាន{Z}យីហោ ( {shop} ) ដែល{Z}មាន{Z}អាស័យដ្ឋាន{Z}ប្រកប{Z}អាជីវកម្ម {address} ។",
                    f"អាស្រ័យហេតុនេះ ខ្ញុំបាទ/នាងខ្ញុំ សូម{Z}ជូន{Z}ភ្ជាប់{Z}មក{Z}ជាមួយ{Z}នូវ{Z}ឯកសារ{Z}មួយ{Z}ចំនួន ដែល{Z}តម្រូវ{Z}ដោយ {name} និង{Z}សូម{Z}សន្យាថា នឹង{Z}គោរព{Z}តាម{Z}ច្បាប់ និង{Z}បទប្បញ្ញត្តិ ដែល{Z}មាន{Z}ជាធរមាន ។"]
            decide = f"សម្រេច{Z}ផ្ដល់{Z}លិខិត{Z}អនុញ្ញាត"
        body += [f"សេចក្ដី{Z}ដូចបាន{Z}គោរព{Z}ជម្រាបជូន{Z}ខាងលើ សូម លោកស្រីនាយិកា មេត្តា{Z}ពិនិត្យ និង{Z}{decide}{Z}ប្រកប{Z}អាជីវកម្ម{Z}ប្ដូរប្រាក់{Z}ដល់ ខ្ញុំបាទ/នាងខ្ញុំ តាម{Z}ការ{Z}ស្នើសុំ{Z}ដោយ{Z}ក្ដី{Z}អនុគ្រោះ ។",
                 f"សូម លោកស្រីនាយិកា មេត្តា{Z}ទទួល{Z}នូវ{Z}ការ{Z}គោរព{Z}អំពី ខ្ញុំបាទ/នាងខ្ញុំ ។"]
        words = ("កម្មវត្ថុ :", "យោង :", "ហត្ថលេខា", "ឈ្មោះ", "លេខទូរស័ព្ទ")
    else:
        dated = f" of {before['date_en']}" if before.get("date_en") else ""
        if renewal:
            subject, reference = "Request to renew the money changer license.", f"Money changer license No. {number}{dated}."
            until = f" is valid until 31 December {before['licence_year']}" if before.get("licence_year") else " is ending"
            body = [f"With regard to the above I respectfully inform you that my money changer license No. {number}{dated}{until}. In accordance with {PRAKAS['en']} I request its renewal for one more year."]
        else:
            subject, reference = "Request for a money changer license.", PRAKAS["en"] + "."
            body = [f"With regard to the above I respectfully request a money changer license for the business ( {shop} ) at {address}.",
                    f"I enclose the documents that {name} requires, and I promise to respect the law and the regulations in force."]
        body += ["I ask you kindly to examine this request and to grant the license.", "Please accept the assurance of my respect."]
        words = ("Subject:", "Reference:", "Signature", "Name", "Telephone")
    for caption, text in ((words[0], subject), (words[1], reference)):
        page.put(25, y, 22, caption, 11, 8, bold=True)
        y = page.put(48, y, wide - 23, text, 11, 8, 3)
    y += 2
    for text in body:
        y = page.put(25, y, wide, text, 11, 8, 9, indent="          ") + 2
    page.below(y, page.pdf.h - 75)
    half = 25 + wide / 2 - 10
    y = page.put(half, max(y, page.pdf.h - 88), wide / 2 + 10, LUNAR if km else "", 9, 7, align="R")
    y = page.put(half, y, wide / 2 + 10, _dated(_province(premises, lang), ".............................................."), 10.5, 7.5, align="R")
    page.put(half, y, wide / 2 + 10, words[2], 11, 7.5, align="C")
    y = page.put(half + 8, page.pdf.h - 35, wide / 2, f"{words[3]} : {_name(person, 'kh' if km else 'en')}", 10.5, 7, 2)
    page.put(half + 8, y, wide / 2, f"{words[4]} : {person.get('phone') or ''}", 10.5, 7)


def receipt(page: Page, content: dict[str, Any], office: dict[str, str], lang: str, paid: bool) -> None:
    km = lang == "km"
    person, premises = content.get("applicant") or {}, content.get("premises") or {}
    tag, year = "kh" if km else "en", str(content["licence_year"])
    digits = (lambda t: str(t).translate(DIGITS)) if km else str
    say = (lambda a, b: a) if km else (lambda a, b: b)
    if paid:
        amount = f"{digits(content['amount'])} {say('រៀល', 'riel') if content['currency'] == 'KHR' else content['currency']}"
        plain = str(content["amount"]).replace(",", "")
        if km and content["currency"] == "KHR" and plain.isdigit():
            amount += f" ({in_khmer_words(int(plain))}រៀលគត់)"
        title, first = say("បង្កាន់ដៃទទួលប្រាក់", "Payment receipt"), say("បានទទួលប្រាក់ពីឈ្មោះ", "Received from")
        last = [(say("អត្ថន័យ", "For"), say(f"បង់ប្រាក់{Z}សោហ៊ុយ{Z}លិខិត{Z}អនុញ្ញាត{Z}ប្រចាំឆ្នាំ {digits(year)}", f"license fee for the year {year}")), (say("ចំនួនប្រាក់", "Amount"), amount)]
    else:
        title, first = say("បង្កាន់ដៃទទួលពាក្យស្នើសុំ", "Acknowledgement of a filed application"), say("បានទទួលពាក្យស្នើសុំពីឈ្មោះ", "Application of")
        last = [(say("អត្ថន័យ", "For"), say(f"ពាក្យស្នើសុំ{Z}លិខិត{Z}អនុញ្ញាត{Z}ប្រចាំឆ្នាំ {digits(year)}", f"license for the year {year}")), ("", say(f"បង្កាន់ដៃនេះ{Z}មិនមែនជា{Z}ភស្តុតាង{Z}នៃការបង់ប្រាក់ទេ។", "This is no proof of payment."))]
    rows = [(first, _name(person, tag)), (say("អាស័យដ្ឋាន", "Address"), content.get(f"home_{tag}") or ""), (say("ទីតាំងអាជីវកម្ម", "Place of business"), _place(premises, premises.get(f"address_line_{tag}") or "", lang)),
            (say("នាមករណ៍", "Trading name"), premises.get("trading_name") or ""), *last]
    half = page.pdf.w / 2
    page.pdf.set_dash_pattern(1.5, 1.5)
    page.pdf.line(half, 12, half, page.pdf.h - 14)
    page.pdf.set_dash_pattern()
    for x in (18, half + 14):       # one half for the applicant, one for the office
        wide = half - 32
        page.put(x + wide / 2, 12, wide / 2, say("ព្រះរាជាណាចក្រកម្ពុជា", "Kingdom of Cambodia"), 11, 7, bold=True, align="C")
        page.put(x + wide / 2, 19, wide / 2, say("ជាតិ សាសនា ព្រះមហាក្សត្រ", "Nation Religion King"), 9.5, 7, align="C")
        y = page.put(x, 22, wide / 2, office[lang], 10, 6.5, 4, bold=True)
        page.put(x, y, wide, say(f"លេខ: {content['receipt_no']}", f"No. {content['receipt_no']}"), 10, 6.5)
        y = page.put(x, 52, wide, title, 14, 9, bold=True, align="C") + 4
        for caption, value in rows:
            y = page.put(x, y, wide, f"{caption}: {value}" if caption else value, 10.5, 7.5, 3)
        y = page.put(x, y + 1, wide, _dated(_province(premises, lang), content["day_kh" if km else "day_en"]), 10, 7, align="R")
        page.below(y, page.pdf.h - 52)
        for at, (caption, value) in enumerate(((say("អ្នកប្រគល់", "Handed over by"), _name(person, tag)), (say("អ្នកទទួល", "Received by"), content.get(f"received_by_{tag}") or ""))):
            page.put(x + at * wide / 2, page.pdf.h - 52, wide / 2, caption, 11, 7, bold=True, align="C")
            page.put(x + at * wide / 2, page.pdf.h - 28, wide / 2, value, 10, 6, 2, align="C")


def draw(kind: str, lang: str, content: dict[str, Any], *, office: dict[str, str], paper: str, reference: str, created: datetime, title: str) -> tuple[bytes, list[str]]:
    page = Page(created, paper, landscape=not kind.endswith("_REQUEST"))
    if lang not in ("km", "en"):
        page.findings.append("Layout C exists in Khmer and English only")
        lang = "en"
    if kind.endswith("_LETTER"):
        licence(page, content, office)
    elif kind.endswith("_REQUEST"):
        request(page, content, office, lang, kind == "RENEWAL_REQUEST")
    else:
        receipt(page, content, office, lang, kind == "PAYMENT_RECEIPT")
    return page.done(title, reference)

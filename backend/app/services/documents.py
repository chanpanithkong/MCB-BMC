"""PDF, Excel and CSV files. Khmer is shaped by HarfBuzz with the bundled font, so a file looks the same on every computer."""
import csv
import hashlib
import io
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from fontTools.ttLib import TTFont
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONTS = {"main": ("KantumruyPro-Khmer-Regular.ttf", "KantumruyPro-Khmer-SemiBold.ttf"), "latin": ("Geist-Latin-Regular.ttf", "Geist-Latin-SemiBold.ttf")}


@lru_cache
def font_digest() -> str:
    """Changes when a font file changes, so an old proof no longer covers a new font (FR-139)."""
    total = hashlib.sha256()
    for pair in FONTS.values():
        for name in pair:
            total.update((ASSETS / name).read_bytes())
    return total.hexdigest()


@lru_cache
def _covered() -> frozenset[int]:
    found: set[int] = set()
    for pair in FONTS.values():
        found |= set(TTFont(ASSETS / pair[0]).getBestCmap())
    return frozenset(found)


def missing_glyphs(text: str) -> list[str]:
    ignored = {0x200B, 0x200C, 0x200D, 0x0A, 0x0D, 0x09}
    return sorted({c for c in text if ord(c) not in _covered() and ord(c) not in ignored})


def new_pdf(created: datetime, orientation: str = "P", paper: Any = "A4") -> FPDF:
    pdf = FPDF(orientation=orientation, unit="mm", format=paper)
    for family, (regular, bold) in FONTS.items():
        pdf.add_font(family, "", ASSETS / regular)
        pdf.add_font(family, "B", ASSETS / bold)
    pdf.set_fallback_fonts(["latin"], exact_match=False)
    pdf.set_text_shaping(True)
    pdf.set_creation_date(created)
    pdf.set_margin(15)
    pdf.set_auto_page_break(True, 18)
    return pdf


# ─── Tables ────────────────────────────────────────────────────────────────
def neutral(value: Any) -> Any:
    """SEC-36: a text that a spreadsheet would run as a formula stays a text."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _table(pdf: FPDF, shares: list[int], headers: list[str], rows: list[list[Any]]) -> None:
    """Lines under the rows, headings again on every page. Three times as fast as the table of the library, which measures
    every cell several times: a register of 10,000 letters is an ordinary report (NFR-28)."""
    widths = [pdf.epw * share / sum(shares) for share in shares]
    known: dict[tuple[int, str, str], list[str]] = {}

    def lines_of(at: int, text: str, style: str) -> list[str]:
        key = (at, text, style)
        if key not in known:
            fits = "\n" not in text and pdf.get_string_width(text) <= widths[at] - 2.5
            known[key] = [text] if fits else pdf.multi_cell(widths[at], 6, text, dry_run=True, output="LINES", align="L") or [""]
        return known[key]

    def draw(line: list[Any], style: str = "") -> None:
        pdf.set_font("main", style, 9)
        cells = [lines_of(at, "" if value is None else str(value), style) for at, value in enumerate(line)]
        height = 6 * max(len(c) for c in cells) + 2
        if pdf.will_page_break(height) and pdf.get_y() > pdf.t_margin + 10:
            pdf.add_page()
            if not style:
                draw(headers, "B")
                pdf.set_font("main", style, 9)
        top, x = pdf.get_y(), pdf.l_margin
        for at, cell in enumerate(cells):
            for number, text in enumerate(cell):
                if text:
                    pdf.set_xy(x, top + 1 + 6 * number)
                    pdf.cell(widths[at], 6, text)
            x += widths[at]
        pdf.line(pdf.l_margin, top + height, x, top + height)
        pdf.set_xy(pdf.l_margin, top + height)

    draw(headers, "B")
    for row in rows:
        draw(row)


def table_pdf(title: str, subtitle: str, authority: str, headers: list[str], rows: list[list[Any]], created: datetime, generated: str) -> bytes:
    pdf = new_pdf(created, "L" if len(headers) > 5 else "P")
    pdf.alias_nb_pages()

    def footer():
        pdf.set_y(-13)
        pdf.set_font("main", "", 8)
        pdf.set_text_color(90, 90, 90)
        pdf.cell(0, 5, f"{generated}   {pdf.page_no()}/{{nb}}", align="R")
        pdf.set_text_color(0, 0, 0)

    pdf.footer = footer  # type: ignore[method-assign]
    pdf.add_page()
    pdf.set_font("main", "", 10)
    pdf.cell(0, 6, authority, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("main", "B", 15)
    pdf.cell(0, 9, title, new_x="LMARGIN", new_y="NEXT")
    if subtitle:
        pdf.set_font("main", "", 10)
        pdf.multi_cell(0, 6, subtitle, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("main", "", 9)
    widths = [min(max([len(str(h)), *(len(str(r[i] if r[i] is not None else "")) for r in rows[:300])], default=6), 40) + 4 for i, h in enumerate(headers)]
    _table(pdf, widths, headers, rows)
    return bytes(pdf.output())


HOLDER_HEADS = {"No.": "ល.រ", "Letter no.": "លេខលិខិត", "Name (Khmer)": "ឈ្មោះជាអក្សរខ្មែរ", "Name (English)": "ឈ្មោះជាអក្សរឡាតាំង", "Gender": "ភេទ", "Birth year": "ឆ្នាំកំណើត", "Age": "អាយុ", "Phone": "លេខទូរស័ព្ទ",
                "Address": "អាស័យដ្ឋាន", "Place of business": "ទីតាំងអាជីវកម្ម", "Stall number": "តូបលេខ", "Trading name": "នាមករណ៍", "Notes": "ផ្សេងៗ"}
HOLDER_WIDTHS = {"No.": 11, "Letter no.": 16, "Name (Khmer)": 30, "Name (English)": 34, "Gender": 11, "Birth year": 17, "Age": 11, "Phone": 25, "Address": 62, "Place of business": 32, "Stall number": 24, "Trading name": 27, "Notes": 24}


def holder_page(columns: list[str], rows: list[list[Any]], start: date, end: date, office: str, district: str, made_by: str, created: datetime, generated: str) -> bytes:
    """The list of licence holders as the office prints it: Khmer, landscape, three signatures at the end."""
    from app.services.policy import MONTHS

    digits = str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")

    def day(value: date) -> str:
        return f"ថ្ងៃទី {value.day} ខែ {MONTHS['km'][value.month - 1]} ឆ្នាំ {value.year}".translate(digits)

    heads = [c for c in columns if c in HOLDER_HEADS]
    at = {c: columns.index(c) for c in columns}
    lines = []
    for r in rows:
        line = [r[at[c]] for c in heads]
        line[heads.index("Gender")] = {"FEMALE": "ស្រី", "MALE": "ប្រុស"}.get(r[at["Gender"]], "")
        if r[at["State"]] == "IMPORTED":
            line[-1] = " · ".join(filter(None, [line[-1], "មិនទាន់ផ្ទៀងផ្ទាត់"]))
        lines.append(line)
    pdf = new_pdf(created, "L")
    pdf.set_margin(12)
    pdf.set_auto_page_break(True, 16)
    pdf.alias_nb_pages()

    def footer():
        pdf.set_y(-11)
        pdf.set_font("main", "", 7.5)
        pdf.cell(0, 5, f"{generated}   {pdf.page_no()}/{{nb}}", align="R")

    pdf.footer = footer  # type: ignore[method-assign]
    pdf.add_page()
    pdf.set_font("main", "B", 11)
    pdf.multi_cell(105, 6.5, office, align="L")
    low = pdf.get_y()
    pdf.set_xy(pdf.w - 92, pdf.t_margin)
    pdf.cell(80, 7, "ព្រះរាជាណាចក្រកម្ពុជា", align="C")
    pdf.set_font("main", "", 10)
    pdf.set_xy(pdf.w - 92, pdf.t_margin + 7)
    pdf.cell(80, 7, "ជាតិ សាសនា ព្រះមហាក្សត្រ", align="C")
    pdf.set_xy(pdf.l_margin, max(low, pdf.t_margin + 14) + 3)
    pdf.set_font("main", "B", 14)
    pdf.cell(0, 9, "បញ្ជីរាយឈ្មោះអាជីវករទទួលលិខិតអនុញ្ញាតប្ដូរប្រាក់", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("main", "", 11)
    whole = start.day == 1 and (start.year, start.month) == (end.year, end.month) and date.fromordinal(end.toordinal() + 1).day == 1
    when = f"ក្នុងខែ {MONTHS['km'][start.month - 1]} ឆ្នាំ {start.year}".translate(digits) if whole else f"ពី{day(start)} ដល់{day(end)}"
    pdf.cell(0, 7.5, " · ".join(filter(None, [when, district])), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    _table(pdf, [HOLDER_WIDTHS[c] for c in heads], [HOLDER_HEADS[c] for c in heads], lines)
    if pdf.will_page_break(50):
        pdf.add_page()
    pdf.ln(5)
    pdf.set_font("main", "", 10.5)
    pdf.cell(0, 7, f"សរុប {len(rows)} លិខិត".translate(digits), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, day(created.date()), align="R", new_x="LMARGIN", new_y="NEXT")
    top, part = pdf.get_y(), pdf.epw / 3
    for number, words in enumerate(("នាយក/នាយិកា", "អ្នកត្រួតពិនិត្យ", "អ្នកធ្វើតារាង")):
        pdf.set_xy(pdf.l_margin + part * number, top)
        pdf.cell(part, 7, words, align="C")
    pdf.set_xy(pdf.l_margin + part * 2, top + 24)
    pdf.cell(part, 7, made_by, align="C")
    return bytes(pdf.output())


def workbook(title: str, headers: list[str], rows: list[list[Any]]) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "".join(c for c in title if c not in r"[]:*?/\ ".replace(" ", ""))[:31] or "Report"
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font, cell.fill, cell.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", start_color="0F172A"), Alignment(vertical="center", wrap_text=True)
    for row in rows:
        sheet.append([neutral(v) if isinstance(v, (str, int, float, type(None))) else str(v) for v in row])
    for i in range(1, len(headers) + 1):
        longest = max((len(str(sheet.cell(r, i).value or "")) for r in range(1, min(len(rows), 500) + 2)), default=10)
        sheet.column_dimensions[get_column_letter(i)].width = min(max(longest + 3, 12), 60)
        for r in range(2, len(rows) + 2):
            if isinstance(sheet.cell(r, i).value, str):
                sheet.cell(r, i).number_format = "@"      # leading zeros of a code stay
    sheet.freeze_panes = "A2"
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def csv_file(headers: list[str], rows: list[list[Any]]) -> bytes:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(headers)
    writer.writerows([[neutral("" if v is None else str(v) if not isinstance(v, (int, float)) else v) for v in row] for row in rows])
    return ("\ufeff" + out.getvalue()).encode("utf-8")


def file_type(kind: str) -> Optional[str]:
    return {"pdf": "application/pdf", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "csv": "text/csv; charset=utf-8"}.get(kind)

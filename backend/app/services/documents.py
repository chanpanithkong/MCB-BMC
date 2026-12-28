"""PDF, Excel and CSV files. Khmer is shaped by HarfBuzz with the bundled font, so a file looks the same on every computer."""
import csv
import hashlib
import io
from datetime import datetime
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


def new_pdf(created: datetime, orientation: str = "P") -> FPDF:
    pdf = FPDF(orientation=orientation, unit="mm", format="A4")
    for family, (regular, bold) in FONTS.items():
        pdf.add_font(family, "", ASSETS / regular)
        pdf.add_font(family, "B", ASSETS / bold)
    pdf.set_fallback_fonts(["latin"], exact_match=False)
    pdf.set_text_shaping(True)
    pdf.set_creation_date(created)
    pdf.set_margin(15)
    pdf.set_auto_page_break(True, 18)
    return pdf


# ─── Proof of a certificate template ───────────────────────────────────────
def proof(title: str, fields: list[tuple[str, str, int]], created: datetime) -> tuple[bytes, list[str]]:
    """The template at full size with its longest contents. `fields`: caption, text, lines there is room for."""
    pdf = new_pdf(created)
    pdf.set_auto_page_break(False)
    pdf.add_page()
    findings = []
    for char in missing_glyphs(title + "".join(c + t for c, t, _ in fields)):
        findings.append(f"No glyph for {char} (U+{ord(char):04X})")
    pdf.set_draw_color(150, 150, 150)
    pdf.rect(10, 10, 190, 277)
    pdf.set_y(24)
    pdf.set_font("main", "B", 18)
    pdf.multi_cell(180, 10, title, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)
    for caption, value, room in fields:
        pdf.set_font("main", "", 9)
        pdf.cell(180, 6, caption, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("main", "", 13)
        lines = pdf.multi_cell(180, 8, value, align="L", dry_run=True, output="LINES")
        if len(lines) > room:
            findings.append(f"{caption}: needs {len(lines)} lines, there is room for {room}")
        widest = max((pdf.get_string_width(line) for line in lines), default=0)
        if widest > 180:
            findings.append(f"{caption}: wider than the print area")
        pdf.multi_cell(180, 8, value, align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
    if pdf.get_y() > 280:
        findings.append("The page is too short for the longest contents")
    return bytes(pdf.output()), findings


# ─── Tables ────────────────────────────────────────────────────────────────
def neutral(value: Any) -> Any:
    """SEC-36: a text that a spreadsheet would run as a formula stays a text."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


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
    with pdf.table(col_widths=tuple(widths), line_height=6, padding=1, borders_layout="HORIZONTAL_LINES") as table:
        for line in [headers, *rows]:
            row = table.row()
            for value in line:
                row.cell("" if value is None else str(value))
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

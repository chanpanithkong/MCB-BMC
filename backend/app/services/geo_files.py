"""All places of an authority as one Excel file, out and in (FR-011: codes are texts, leading zeros stay)."""
import io
from typing import Any

from openpyxl import Workbook, load_workbook
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import unprocessable
from app.models.geography import Commune, District, Province, Village
from app.services.documents import neutral

SHEETS = [("Provinces", Province, "branch_code", None, None), ("Districts", District, "district_code", "province_id", Province), ("Communes", Commune, "commune_code", "district_id", District), ("Villages", Village, "village_code", "commune_id", Commune)]
HEAD = ["code", "parent_code", "name_kh", "name_en"]


async def write_places(db: AsyncSession) -> bytes:
    book, codes = Workbook(), {}
    book.remove(book.active)
    for title, model, code, parent_field, _ in SHEETS:
        sheet = book.create_sheet(title)
        sheet.append(HEAD)
        for row in (await db.execute(select(model).order_by(getattr(model, code)))).scalars():
            codes[row.id] = getattr(row, code)
            sheet.append([getattr(row, code), codes.get(getattr(row, parent_field)) if parent_field else None, neutral(row.name_kh), neutral(row.name_en)])
            for cell in sheet[sheet.max_row]:
                cell.number_format = "@"
        for column, width in zip("ABCD", (16, 16, 40, 40)):
            sheet.column_dimensions[column].width = width
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


async def read_places(db: AsyncSession, data: bytes) -> dict[str, Any]:
    """New places come in as drafts. A place that is there already is left alone; a line with a fault stops the whole file."""
    try:
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        sheets = {t: list(book[t].iter_rows(values_only=True)) for t, *_ in SHEETS if t in book.sheetnames}
    except Exception as exc:
        raise unprocessable("UNREADABLE_FILE", "This is not an Excel file", "នេះមិនមែនជាឯកសារ Excel ទេ", [{"field": "file"}]) from exc
    if not sheets:
        raise unprocessable("UNREADABLE_FILE", "The file needs the sheets Provinces, Districts, Communes, Villages", "ឯកសារត្រូវមានសន្លឹក Provinces, Districts, Communes, Villages", [{"field": "file"}])
    created, skipped, faults = 0, 0, []
    for title, model, code, parent_field, parent_model in SHEETS:
        rows = sheets.get(title) or []
        if not rows:
            continue
        head = [str(h or "").strip().lower() for h in rows[0]]
        if not set(HEAD) - ({"parent_code"} if parent_field is None else set()) <= set(head):
            raise unprocessable("UNREADABLE_FILE", f"{title}: the first line needs {', '.join(HEAD)}", details=[{"field": "file"}])
        known = {getattr(r, code): r for r in (await db.execute(select(model))).scalars()}
        _, _, parent_code, _, _ = next((s for s in SHEETS if s[1] is parent_model), (None,) * 5)
        parents = {getattr(r, parent_code): r.id for r in (await db.execute(select(parent_model))).scalars()} if parent_model else {}
        for at, values in enumerate(rows[1:], 2):
            line = {k: str(v).strip() if v is not None else "" for k, v in zip(head, values)}
            if not any(line.values()):
                continue
            problem = "no code" if not line["code"] else "code longer than 30 characters" if len(line["code"]) > 30 else "name missing" if not line["name_kh"] or not line["name_en"] else \
                f"parent {line.get('parent_code') or '(empty)'} is unknown" if parent_model and line.get("parent_code") not in parents else None
            if problem:
                faults.append({"sheet": title, "line": at, "problem": problem})
            elif line["code"] in known:
                skipped += 1
            else:
                row = model(**{code: line["code"], "name_kh": line["name_kh"][:200], "name_en": line["name_en"][:200], "state": "DRAFT"}, **({parent_field: parents[line["parent_code"]]} if parent_field else {}))
                db.add(row)
                known[line["code"]] = row
                created += 1
        await db.flush()
    if faults:
        raise unprocessable("FILE_HAS_FAULTS", f"Nothing was imported. {len(faults)} lines need attention.", f"មិនបាននាំចូលទេ។ មាន {len(faults)} ជួរត្រូវពិនិត្យ។", faults[:100])
    return {"created": created, "already_there": skipped}

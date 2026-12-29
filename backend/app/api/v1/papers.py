"""Opening the files of M09 and M10 through a link that works for two minutes. The rights are checked when the link is made and again when it is used."""
import uuid

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import tenancy
from app.core.database import get_db
from app.core.deps import CurrentUser, load_rights, require_permission
from app.core.exceptions import AppException, conflict, forbidden, not_found
from app.models.auth import User
from app.models.base import as_utc, utc_now
from app.models.licensing import Letter
from app.models.printing import Certificate, Receipt
from app.resources.documents import PRINT_AGAIN
from app.resources.letters import LIVE
from app.resources.reporting import legacy_comparison, usable
from app.schemas.common import ok
from app.services import attachments, documents, layouts
from app.services.common import emit_event
from app.services.engine import RESOURCES, Ctx, plain, visible
from app.services.policy import totals_by_currency
from app.services.print_files import PREVIEW, repeated, stored

router = APIRouter()
# path -> the right that opens its files
RIGHTS = {"certificates": ("doc", "V"), "print-jobs": ("doc", "M"), "reprints": ("doc", "M"), "exports": ("rpt", "C")}


def _expired() -> AppException:
    return AppException(410, "EXPORT_EXPIRED", "This file was available for 15 minutes. Make a new export; the report is still there.", "ឯកសារនេះអាចទាញយកបានតែ 15 នាទី។ សូមធ្វើការនាំចេញថ្មី។ របាយការណ៍នៅមានដដែល។")


async def _link(kind: str, record_id: uuid.UUID, me: CurrentUser, db: AsyncSession):
    res, now = RESOURCES[kind], utc_now()
    if me.tenant.read_only:
        raise AppException(503, "WRITER_UNAVAILABLE", "This authority is read-only until its recovery is reconciled.", "អាជ្ញាធរនេះអាចអានបានតែប៉ុណ្ណោះ។")
    row = (await db.execute(visible(res, me, RIGHTS[kind][1]).where(res.model.id == record_id).with_for_update())).scalar_one_or_none()
    if row is None:
        raise not_found(res.title)
    if kind == "exports" and not usable(row, now):
        raise _expired()
    if not row.object_key:
        raise conflict("NO_FILE", f"There is no file, because the record is {row.state}.", "មិនមានឯកសារទេ ដោយសារស្ថានភាពនៃកំណត់ត្រានេះ។", {"state": row.state})
    details = {"digest": row.digest}
    if kind == "print-jobs" and row.certificate_id:       # the letter may have been voided after the release
        letter = (await db.execute(select(Letter).join(Certificate, Certificate.letter_id == Letter.id).where(Certificate.id == row.certificate_id).with_for_update(of=Letter))).scalar_one()
        if letter.state not in LIVE:
            raise conflict("LETTER_NOT_ISSUED", f"This letter is {letter.state}, so its original cannot be printed.", "លិខិតនេះមិនស្ថិតក្នុងស្ថានភាពបានចេញទេ ដូច្នេះមិនអាចបោះពុម្ពច្បាប់ដើមបានទេ។", {"state": letter.state})
    if kind == "print-jobs":       # AC-089: the original leaves once; a jam or a reload within some minutes is no second print
        if row.printed_at and now - as_utc(row.printed_at) > PRINT_AGAIN:
            raise conflict("ORIGINAL_PRINTED", "The original was printed already. Ask for a reprint; it is marked as a copy.", "ច្បាប់ដើមត្រូវបានបោះពុម្ពរួចហើយ។ សូមស្នើសុំបោះពុម្ពឡើងវិញ។ វានឹងមានសញ្ញាថាជាច្បាប់ចម្លង។", {"printed_at": plain(row.printed_at)})
        row.printed_at, row.state = row.printed_at or now, "PRINTED"
        details["copies"] = row.copies
    if kind == "reprints":
        row.printed_at = row.printed_at or now
        details |= {"copies": row.copies, "copy_no": row.copy_no, "purpose": row.reason}
    if kind == "exports":
        details["purpose"] = row.purpose
    await emit_event(db, f"{res.entity}.opened", f"{res.entity}:{row.id}", me.username, details)       # SEC-34
    await db.commit()
    return ok({"grant": attachments.make_link(row.id, me.tenant.id, me.id, kind), "seconds": attachments.LINK_SECONDS})


@router.post("/certificates/{record_id}/link", tags=["Certificates"], summary="A link to a marked preview")
async def certificate_link(record_id: uuid.UUID, me: CurrentUser = Depends(require_permission("doc", "view")), db: AsyncSession = Depends(get_db)):
    return await _link("certificates", record_id, me, db)


@router.post("/print-jobs/{record_id}/link", tags=["Print jobs"], summary="A link to the original, once")
async def job_link(record_id: uuid.UUID, me: CurrentUser = Depends(require_permission("doc", "manage", "print-jobs")), db: AsyncSession = Depends(get_db)):
    return await _link("print-jobs", record_id, me, db)


@router.post("/reprints/{record_id}/link", tags=["Reprints"], summary="A link to the marked copy")
async def reprint_link(record_id: uuid.UUID, me: CurrentUser = Depends(require_permission("doc", "manage", "reprints")), db: AsyncSession = Depends(get_db)):
    return await _link("reprints", record_id, me, db)


@router.post("/exports/{record_id}/link", tags=["Exports"], summary="A link to the exported file, for 15 minutes after the export")
async def export_link(record_id: uuid.UUID, me: CurrentUser = Depends(require_permission("rpt", "create", "exports")), db: AsyncSession = Depends(get_db)):
    return await _link("exports", record_id, me, db)


@router.get("/documents/file", tags=["Print jobs"], summary="The file behind such a link")
async def open_file(grant: str = Query(..., min_length=40, max_length=600), db: AsyncSession = Depends(get_db)):
    found = attachments.read_link(grant, tuple(RIGHTS))
    if found is None:
        raise AppException(410, "LINK_EXPIRED", "This link has run out. Open the file again from its record.", "តំណនេះផុតកំណត់ហើយ។ សូមបើកឯកសារម្តងទៀតពីកំណត់ត្រារបស់វា។")
    await tenancy.bind(db, "tenant", found["tenant"], found["user"])
    user = (await db.execute(select(User).where(User.id == found["user"]))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise forbidden()
    kind, me = found["kind"], await load_rights(db, user)
    module, letter = RIGHTS[kind]
    if not me.has_permission(module, letter, kind):
        raise forbidden()
    res = RESOURCES[kind]
    row = (await db.execute(visible(res, me, letter).where(res.model.id == found["file"]))).scalar_one_or_none()
    if row is None:
        raise not_found(res.title)
    if kind == "exports" and not usable(row, utc_now()):
        raise _expired()
    data, extension = await stored(row), "pdf"
    if kind == "certificates":
        data = layouts.marked(data, PREVIEW, "PREVIEW, not valid. Print the original with a print job.", utc_now())
    elif kind == "exports":
        extension = row.file_format
    else:
        data = repeated(data, row.copies)
    return Response(data, media_type=documents.file_type(extension), headers={"Content-Disposition": f'{"inline" if extension == "pdf" else "attachment"}; filename="{res.entity}_{str(row.id)[:8]}.{extension}"',
                                                                              "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"})


@router.get("/receipts/totals", tags=["Receipts"], summary="Recorded payments, one total per currency (FR-138)")
async def receipt_totals(me: CurrentUser = Depends(require_permission("doc", "view")), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(visible(RESOURCES["receipts"], me).where(Receipt.state == "RECORDED", Receipt.receipt_kind == "PAYMENT"))).scalars().all()
    return ok({"payments": len(rows), "totals": totals_by_currency([{"currency": r.currency, "amount": plain(r.amount)} for r in rows])})


@router.get("/monthly-rows/legacy-comparison", tags=["Monthly rows"], summary="What the report of the old database would show")
async def compare_with_old_report(request: Request, me: CurrentUser = Depends(require_permission("rpt", "view")), db: AsyncSession = Depends(get_db)):
    if me.region("rpt", "V") is not None:
        raise forbidden()
    return ok(await legacy_comparison(Ctx(db, me, request)))

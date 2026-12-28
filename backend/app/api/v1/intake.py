"""Files of an application: upload, and opening one through a link that works for two minutes (SEC-17, INT-02)."""
import re
import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.notifications import notify
from app.core import tenancy
from app.core.database import get_db
from app.core.deps import CurrentUser, load_rights, require_permission
from app.core.exceptions import AppException, forbidden, not_found, unprocessable
from app.models.auth import User
from app.models.licensing import Application, Evidence
from app.resources.intake import checklist, open_case
from app.schemas.common import ok
from app.services import attachments
from app.services.common import emit_event
from app.services.engine import RESOURCES, Ctx, audit, knows_applicants, serialize, visible
from app.services.storage_service import delete_object, load_object, store_object

router = APIRouter(prefix="/evidence", tags=["Evidence"])


@router.post("/upload", status_code=201, summary="API-APP-017: upload a file for one checklist position")
async def upload(request: Request, file: UploadFile = File(...), application_id: uuid.UUID = Form(...), requirement_id: uuid.UUID = Form(...),
                 me: CurrentUser = Depends(require_permission("app", "create", "evidence")), db: AsyncSession = Depends(get_db)):
    if me.tenant.read_only:
        raise AppException(503, "WRITER_UNAVAILABLE", "This authority is read-only until its recovery is reconciled.", "អាជ្ញាធរនេះអាចអានបានតែប៉ុណ្ណោះ។")
    ctx = Ctx(db, me, request)
    if (await db.execute(visible(RESOURCES["applications"], me, "C").where(Application.id == application_id))).scalar_one_or_none() is None:
        raise unprocessable("UNKNOWN_REFERENCE", "application_id was not found in this authority", "រកមិនឃើញពាក្យស្នើសុំនេះទេ", [{"field": "application_id"}])
    name = re.sub(r"[\x00-\x1f<>:\"/\\|?*]", "_", (file.filename or "file").replace("\\", "/").rsplit("/", 1)[-1]).strip()[-200:] or "file"
    data, content_type, kind = await attachments.prepared(await file.read(attachments.MAX_BYTES + 1), name)
    result, note = await attachments.scan(data)      # before the row lock: a scan may take a while
    case = await open_case(ctx, application_id)
    if requirement_id not in {i.id for i in await checklist(ctx, case.operation_year_id, case.request_kind, case.checklist_version)}:
        raise unprocessable("WRONG_POSITION", "This position is not on the checklist of the application", "ធាតុនេះមិនមាននៅក្នុងបញ្ជីត្រួតពិនិត្យនៃពាក្យស្នើសុំទេ", [{"field": "requirement_id"}])
    row = Evidence(application_id=case.id, requirement_id=requirement_id, object_key="", digest=attachments.digest(data), file_name=name, content_type=content_type, size_bytes=len(data), scan_result=result, state="DRAFT")
    if result == attachments.INFECTED:      # never stored; the row says why the position is still open
        row.state, row.reject_reason = "REJECTED", f"Malware: {note}"
        await notify(db, title="A file with malware was refused", message=f"{note}. Application {str(case.id)[:8]}, uploaded by {me.username}.", severity="WARNING", role_code="OPERATIONS_LEAD", category="incident")
    else:
        row.object_key = attachments.new_key(me.tenant.id, kind)
        row.storage = await store_object(row.object_key, data, content_type)
    try:
        db.add(row)
        await db.flush()
        await audit(ctx, "evidence", "CREATE", row, after={"application_id": case.id, "requirement_id": requirement_id, "digest": row.digest, "scan_result": result, "size_bytes": row.size_bytes})
        answer = (await serialize(ctx, RESOURCES["evidence"], [row], detail=True))[0]
        await db.commit()
    except Exception:
        if row.object_key:
            await delete_object(row.object_key, row.storage)
        raise
    return ok(answer)


def _may_open(row: Evidence | None) -> Evidence:
    if row is None or not row.object_key:
        raise not_found("Evidence")
    if row.scan_result != attachments.CLEAN:
        raise AppException(409, "NOT_SCANNED", "The malware scanner has not cleared this file yet. Try again in a few minutes.", "ឯកសារនេះមិនទាន់ត្រូវបានស្កេនមេរោគទេ។ សូមព្យាយាមម្តងទៀតក្នុងពេលបន្តិចទៀត។")
    return row


@router.post("/{evidence_id}/link", summary="A link to the file for two minutes")
async def link(evidence_id: uuid.UUID, me: CurrentUser = Depends(require_permission("app", "view")), db: AsyncSession = Depends(get_db)):
    if not knows_applicants(me):      # identity cards are for the people who work on the case (SRS 16.6)
        raise forbidden()
    row = _may_open((await db.execute(visible(RESOURCES["evidence"], me).where(Evidence.id == evidence_id))).scalar_one_or_none())
    await emit_event(db, "evidence.opened", f"evidence:{row.id}", me.username, {})
    await db.commit()
    return ok({"grant": attachments.make_link(row.id, me.tenant.id, me.id), "seconds": attachments.LINK_SECONDS})


@router.get("/file", summary="The file behind such a link")
async def open_file(grant: str = Query(..., min_length=40, max_length=600), db: AsyncSession = Depends(get_db)):
    """No sign-in header here, because the browser opens it in a tab of its own. The rights are checked once more."""
    found = attachments.read_link(grant)
    if found is None:
        raise AppException(410, "LINK_EXPIRED", "This link has run out. Open the file again from its record.", "តំណនេះផុតកំណត់ហើយ។ សូមបើកឯកសារម្តងទៀតពីកំណត់ត្រា។")
    await tenancy.bind(db, "tenant", found["tenant"], found["user"])
    user = (await db.execute(select(User).where(User.id == found["user"]))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise forbidden()
    me = await load_rights(db, user)
    if not me.has_permission("app", "V") or not knows_applicants(me):
        raise forbidden()
    row = _may_open((await db.execute(visible(RESOURCES["evidence"], me).where(Evidence.id == found["file"]))).scalar_one_or_none())
    data = await load_object(row.object_key, row.storage)
    if data is None or attachments.digest(data) != row.digest:
        raise AppException(409, "FILE_CHANGED", "The stored file is missing or is not the one that was uploaded.", "ឯកសារដែលបានរក្សាទុកបាត់ ឬខុសពីឯកសារដើម។")
    extension = row.object_key.rsplit(".", 1)[-1]
    return Response(data, media_type=row.content_type, headers={
        "Content-Disposition": f'inline; filename="evidence_{str(row.id)[:8]}.{extension}"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"})

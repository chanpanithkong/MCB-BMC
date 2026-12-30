"""Endpoints that are more than list, create, change and one action: uploads, files, checks for other modules, reports."""
import asyncio
import re
import uuid
from datetime import date, datetime, timedelta
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import tenancy
from app.core.database import get_db
from app.core.deps import CurrentUser, check_assurance, get_client_ip, get_current_user, require_permission
from app.core.exceptions import AppException, conflict, forbidden, not_found, unprocessable
from app.models.base import as_utc, utc_now
from app.models.geography import District
from app.models.jurisdiction import Jurisdiction, LicenceClass
from app.models.languages import TemplateReview
from app.resources.languages import missing_proofs, render_proof
from app.resources.privacy import approved_fields, collect
from app.schemas.common import ok
from app.services import access_import, documents
from app.services.common import get_system_settings, record_audit_log
from app.services.engine import RESOURCES, Ctx, audit, serialize
from app.services.geo_files import read_places, write_places
from app.services.policy import currency_rule_at, merged_strings, policy_at, published_packs, quantize, totals_by_currency
from app.services.reports import REPORTS
from app.services.writer import writer_problem

router = APIRouter()
XLSX = documents.file_type("xlsx")


def download(data: bytes, name: str, kind: str, inline: bool = False) -> Response:
    return Response(data, media_type=documents.file_type(kind), headers={"Content-Disposition": f'{"inline" if inline else "attachment"}; filename="{name}"', "Cache-Control": "no-store"})


# ─── Migration ─────────────────────────────────────────────────────────────
@router.post("/batches/upload", tags=["Batches"], summary="API-MIG-002: upload a snapshot")
async def upload_batch(request: Request, file: UploadFile = File(...), captured_at: AwareDatetime = Form(...), me: CurrentUser = Depends(require_permission("mig", "create")), db: AsyncSession = Depends(get_db)):
    if me.tenant.read_only:
        raise AppException(503, "WRITER_UNAVAILABLE", "This authority is read-only until its recovery is reconciled.", "អាជ្ញាធរនេះអាចអានបានតែប៉ុណ្ណោះ។")
    access_import.check_window()
    ctx = Ctx(db, me, request)
    batch, new = await access_import.receive(db, await file.read(access_import.MAX_BYTES + 1), file.filename or "snapshot", captured_at)
    if new:
        await audit(ctx, "batches", "CREATE", batch, after={"file_digest": batch.file_digest, "source_name": batch.source_name})
    await db.commit()
    return ok({**(await serialize(ctx, RESOURCES["batches"], [batch], detail=True))[0], "existing": not new})


# ─── Geography ─────────────────────────────────────────────────────────────
@router.get("/geography/export", tags=["Provinces"])
async def export_places(me: CurrentUser = Depends(require_permission("geo", "view")), db: AsyncSession = Depends(get_db)):
    return download(await write_places(db), f"places_{me.today()}.xlsx", "xlsx")


@router.post("/geography/import", tags=["Provinces"])
async def import_places(request: Request, file: UploadFile = File(...), me: CurrentUser = Depends(require_permission("geo", "manage")), db: AsyncSession = Depends(get_db)):
    data = await file.read(20 * 1024 * 1024 + 1)
    if len(data) > 20 * 1024 * 1024:
        raise unprocessable("ERR_VALIDATION_FAILED", "The file is larger than 20 MB", "ឯកសារធំជាង 20 MB", [{"field": "file"}])
    result = await read_places(db, data)
    await record_audit_log(db, user_id=me.id, role_code=me.role_code[:40], client_ip=get_client_ip(request), endpoint=request.url.path, action="IMPORT", entity_type="geography", entity_id=None, new_values=result, actor_ref=me.username)
    await db.commit()
    return ok(result)


# ─── Jurisdiction policies ─────────────────────────────────────────────────
@router.get("/policy-versions/resolve", tags=["Policy versions"])
async def resolve_policy(jurisdiction_id: uuid.UUID, licence_scope: str = Query("MONEY_CHANGER", max_length=60), at: Optional[datetime] = None, _: CurrentUser = Depends(require_permission("jur", "view")), db: AsyncSession = Depends(get_db)):
    """The one version that governs an instant: start included, end not (FR-123)."""
    if at is not None and at.tzinfo is None:
        raise unprocessable("ERR_VALIDATION_FAILED", "The time needs a zone, for example +07:00", "ពេលវេលាត្រូវមានល្វែងម៉ោង", [{"field": "at"}])
    policy = await policy_at(db, jurisdiction_id, licence_scope, at or utc_now())
    if policy is None:
        raise not_found("Policy for this moment")
    classes = (await db.execute(select(LicenceClass).where(LicenceClass.policy_version_id == policy.id))).scalars()
    return ok({"id": str(policy.id), "version_no": policy.version_no, "effective_at": as_utc(policy.effective_at).isoformat(), "ends_at": as_utc(policy.ends_at).isoformat() if policy.ends_at else None,
               "classes": [{"class_code": c.class_code, "activity_codes": c.activity_codes, "document_set": c.document_set, "valid_months": c.valid_months, "renewal_days": c.renewal_days} for c in classes]})


# ─── Languages ─────────────────────────────────────────────────────────────
@router.get("/locale-packs/interface", tags=["Locale packs"])
async def interface_texts(tag: Optional[str] = Query(None, max_length=20), _: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Published languages for the menu, and the texts of one of them with its fallbacks filled in (FR-131)."""
    packs = await published_packs(db)
    data: dict[str, Any] = {"languages": [{"tag": t, "direction": p.direction, "revision_no": p.revision_no} for t, p in sorted(packs.items())]}
    if tag in packs:
        data |= {"tag": tag, "direction": packs[tag].direction, "texts": merged_strings(tag, packs)}
    return ok(data)


class Totals(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amounts: List[str] = Field(..., min_length=1, max_length=500)


@router.post("/currency-rules/totals", tags=["Currency rules"])
async def add_up(payload: Totals, _: CurrentUser = Depends(require_permission("loc", "view")), db: AsyncSession = Depends(get_db)):
    """10.13 USD and 40000 KHR give two totals, never one (FR-138)."""
    rows, rules = [], {}
    for text in payload.amounts:
        match = re.fullmatch(r"\s*([\d.]+)\s+([A-Z]{3})\s*", text)
        if not match:
            raise unprocessable("ERR_VALIDATION_FAILED", f"{text} is not an amount such as 10.13 USD", details=[{"field": "amounts"}])
        currency = match[2]
        rules[currency] = rules.get(currency) or await currency_rule_at(db, currency, utc_now())
        rows.append(quantize(match[1], rules[currency]))
    return ok({"rows": rows, "totals": totals_by_currency(rows)})


@router.get("/template-reviews/{review_id}/proof", tags=["Template reviews"])
async def proof_file(review_id: uuid.UUID, request: Request, me: CurrentUser = Depends(require_permission("loc", "view")), db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(TemplateReview).where(TemplateReview.id == review_id))).scalar_one_or_none()
    if row is None:
        raise not_found("Template review")
    return download((await render_proof(Ctx(db, me, request), row))[0], f"proof_{str(row.id)[:8]}.pdf", "pdf", inline=True)


class Release(BaseModel):
    model_config = ConfigDict(extra="forbid")
    jurisdiction_id: uuid.UUID
    form_kind: str = Field(..., min_length=2, max_length=40)


@router.post("/template-reviews/release-check", tags=["Template reviews"])
async def release_check(payload: Release, request: Request, me: CurrentUser = Depends(require_permission("loc", "view")), db: AsyncSession = Depends(get_db)):
    office = await Ctx(db, me, request).get(Jurisdiction, payload.jurisdiction_id, "jurisdiction_id")
    missing = await missing_proofs(db, office, payload.form_kind)
    if missing:
        raise conflict("PROOF_MISSING", "Signed proofs are missing: " + ", ".join(f"{m['form_kind']} {m['variant']} ({m['language']})" for m in missing) + ".", "ខ្វះភស្តុតាងដែលបានចុះហត្ថលេខា។", {"missing": missing})
    return ok({"released": True, "form_kind": payload.form_kind, "languages": office.official_languages})


# ─── Privacy ───────────────────────────────────────────────────────────────
@router.get("/data-policies/intake-schema", tags=["Data policies"])
async def intake_schema(jurisdiction_id: uuid.UUID, me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """The fields that intake may ask for. A field without a published purpose is not in the answer (FR-141)."""
    if not (me.has_permission("gov", "V") or me.has_permission("cus", "V")):
        raise forbidden()
    return ok({"fields": list((await approved_fields(db, jurisdiction_id)).values())})


class CollectRequest(BaseModel):
    token: str = Field(..., min_length=20, max_length=100)


@router.post("/disclosures/collect", tags=["Disclosures"])
async def collect_disclosure(payload: CollectRequest, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    """For the recipient, who has no account: the token itself is the right, once."""
    from app.api.v1.auth import limit_attempts

    limit_attempts(request)
    await tenancy.bind(db, "installation")
    response.headers["Cache-Control"] = "no-store"
    return ok(await collect(db, payload.token))


# ─── Operations ────────────────────────────────────────────────────────────
@router.get("/service-sites/writer", tags=["Service sites"])
async def writer_state(me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    problem = await writer_problem(db)
    return ok({"can_issue": problem is None, "reason": problem, "read_only": me.tenant.read_only})


# ─── Reports ───────────────────────────────────────────────────────────────
@router.get("/reports", tags=["Reports"])
async def list_reports(me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    mine = [r for r in REPORTS.values() if r.allowed(me)]
    districts = [{"id": str(d.id), "code": d.district_code, "name_kh": d.name_kh, "name_en": d.name_en} for d in (await db.execute(select(District).order_by(District.district_code))).scalars()] if any(r.by_district for r in mine) else []
    return ok([{"code": r.code, "title": r.title, "columns": r.columns, "note": r.note, **({"districts": districts} if r.by_district else {})} for r in mine])


@router.get("/reports/{code}", tags=["Reports"])
async def run_report(code: str, request: Request, date_from: Optional[date] = None, date_to: Optional[date] = None, district_id: Optional[uuid.UUID] = None, format: str = Query("json", pattern="^(json|csv|xlsx|pdf)$"),
                     me: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    report = REPORTS.get(code.upper())
    if report is None:
        raise not_found("Report")
    if not report.allowed(me):
        raise forbidden()
    if district_id and not report.by_district:
        raise unprocessable("ERR_VALIDATION_FAILED", "This report has no choice of district", "របាយការណ៍នេះមិនមានជម្រើសស្រុកទេ", [{"field": "district_id"}])
    district = await db.get(District, district_id) if district_id else None
    if district_id and district is None:
        raise unprocessable("ERR_VALIDATION_FAILED", "This district does not exist", "មិនមានស្រុកនេះទេ", [{"field": "district_id"}])
    end = date_to or me.today()
    start = date_from or end - timedelta(days=365)
    if start > end:
        raise unprocessable("ERR_VALIDATION_FAILED", "The first day is after the last one", "ថ្ងៃដំបូងនៅក្រោយថ្ងៃចុងក្រោយ", [{"field": "date_from"}])
    if format != "json":
        check_assurance(me)
    rows = await report.run(db, me, start, end, *([district_id] if report.by_district else []))
    if format == "json":
        return ok({"code": report.code, "title": report.title, "note": report.note, "columns": report.columns, "date_from": str(start), "date_to": str(end), "rows": rows[:1000], "total": len(rows)})
    await record_audit_log(db, user_id=me.id, role_code=me.role_code[:40], client_ip=get_client_ip(request), endpoint=request.url.path, action="EXPORT", entity_type="reports", entity_id=report.code,
                           new_values={"format": format, "rows": len(rows), "date_from": str(start), "date_to": str(end), **({"district_id": str(district_id)} if district_id else {})}, actor_ref=me.username)
    await db.commit()
    now = utc_now()
    if format == "csv":
        data = await asyncio.to_thread(documents.csv_file, report.columns, rows)
    elif format == "xlsx":
        data = await asyncio.to_thread(documents.workbook, report.title, report.columns, rows)
    else:
        if len(rows) > 5000:
            raise unprocessable("REPORT_TOO_LONG", "More than 5,000 lines. Choose a shorter period or Excel.", "លើសពី 5,000 ជួរ។ សូមជ្រើសរើសរយៈពេលខ្លីជាងនេះ ឬ Excel។", [{"field": "date_from"}])
        if report.page:
            names = await get_system_settings(db)
            data = await asyncio.to_thread(report.page, report.columns, rows, start, end, names.org_name_km or me.tenant.office_name, district.name_kh if district else "", me.user.full_name_km or me.user.full_name_en, now.astimezone(me.zone), f"{report.code} · {now.astimezone(me.zone):%Y-%m-%d %H:%M} · {me.username}")
            return download(data, f"{report.code}_{start}_{end}.{format}", format)
        data = await asyncio.to_thread(documents.table_pdf, f"{report.code} {report.title}", f"{start} – {end}. {report.note}".strip(), f"{me.tenant.office_code} · {me.tenant.office_name}", report.columns, rows, now, f"{now.astimezone(me.zone):%Y-%m-%d %H:%M} · {me.username}")
    return download(data, f"{report.code}_{start}_{end}.{format}", format)

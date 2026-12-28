"""M11 Access migration. The rules are in app/services/access_import.py."""
from sqlalchemy import func, select

from app.core.exceptions import conflict, unprocessable
from app.models.migration import Batch, Crosswalk, MigrationException, Reconciliation, SourceRow
from app.services import access_import as imp
from app.services.engine import Action, Ctx, F, Resource, register


# ─── Batches ───────────────────────────────────────────────────────────────
async def _batch_create(ctx: Ctx, data: dict) -> None:
    raise unprocessable("UPLOAD_NEEDED", "Upload the file itself, the digest is computed here: POST /batches/upload", "សូមផ្ទុកឯកសារផ្ទាល់", [{"field": "file_digest"}])


async def _stage(ctx: Ctx, row: Batch, p: dict) -> dict:
    return {"rows": await imp.stage(ctx.db, row)}


async def _classify_all(ctx: Ctx, row: Batch, p: dict) -> dict:
    imp.check_window()
    kinds: dict[str, int] = {}
    for source in (await ctx.db.execute(select(SourceRow).where(SourceRow.batch_id == row.id, SourceRow.state == "STAGED"))).scalars().all():
        kind = await imp.classify(ctx.db, source)
        kinds[kind] = kinds.get(kind, 0) + 1
    row.state = "CLASSIFIED"
    return {"classes": kinds, "inferred_approvals": await ctx.db.scalar(select(func.count(SourceRow.id)).where(SourceRow.batch_id == row.id, SourceRow.inferred_approval.is_(True))),
            "held": await ctx.db.scalar(select(func.count(SourceRow.id)).where(SourceRow.batch_id == row.id, SourceRow.state == "HELD"))}


async def _load_all(ctx: Ctx, row: Batch, p: dict) -> dict:
    imp.check_window()
    result = await imp.load_batch(ctx.db, ctx.tenant.id, row)
    row.state = "LOADED"
    return result


async def _batch_extra(ctx: Ctx, row: Batch) -> dict:
    counts = (await ctx.db.execute(select(SourceRow.table_name, SourceRow.state, func.count(SourceRow.id)).where(SourceRow.batch_id == row.id).group_by(SourceRow.table_name, SourceRow.state))).all()
    tables: dict[str, dict] = {t: {"table": t, "staged": n, "held": 0, "loaded": 0, "waiting": 0} for t, n in (row.row_counts or {}).items()}
    for table, state, n in counts:
        tables[table][{"HELD": "held", "LOADED": "loaded"}.get(state, "waiting")] += n
    return {"tables": [tables[t] for t in imp.TABLES if t in tables]}


register(Resource(
    path="batches", module="mig", model=Batch, title="Batches", ui="UI-MIG-01", api=1, purpose="Recognize a previously staged Access snapshot by digest.",
    label=lambda r: f"{r.source_name} · {r.file_digest[:12]}", search=["source_name", "file_digest"], patch=False, states=["DRAFT", "STAGED", "CLASSIFIED", "LOADED"], duplicate="DUPLICATE_BATCH",
    fields=[F("source_name", "File"), F("file_digest", "Digest (SHA-256)", pattern=r"^[0-9a-f]{64}$", max=64), F("captured_at", "Copied from Access", "time")],
    before_create=_batch_create, extra=_batch_extra,
    actions=[Action("stage", "Stage", _stage, states=["DRAFT"], api="API-MIG-005", help="Reads the eight known tables. Passwords and ethnicity are left out."),
             Action("classify-rows", "Classify all rows", _classify_all, states=["STAGED"], help="Holds every row with a missing parent. Status 0 never counts as an approval."),
             Action("load", "Load", _load_all, states=["CLASSIFIED", "LOADED"], help="Places, periods, disabled staff profiles, applicants, letters, in this order.")]))


# ─── Source rows ───────────────────────────────────────────────────────────
async def _classify(ctx: Ctx, row: SourceRow, p: dict) -> dict:
    imp.check_window()
    kind = await imp.classify(ctx.db, row)
    return {"classification": kind, "inferred_approval": False, "held": row.state == "HELD"}


async def _source_extra(ctx: Ctx, row: SourceRow) -> dict:
    """Column names only, and the values of places: names and numbers of applicants stay encrypted."""
    if not row.payload_encrypted:
        return {"columns": [], "payload_removed": True}
    data = imp.payload(row)
    open_table = row.table_name in ("tbprovinces", "tbdistricts", "tbcommunes", "tbvillages", "tboperationyear")
    return {"columns": sorted(data), "values": data if open_table else None}


register(Resource(
    path="source-rows", module="mig", model=SourceRow, title="Source rows", ui="UI-MIG-02", api=6, purpose="Separate zero status from a verified approval.",
    label=lambda r: f"{r.table_name} · {r.source_key}", search=["table_name", "source_key", "classification", "row_digest"], creatable=False, patch=False, states=["STAGED", "CLASSIFIED", "HELD", "LOADED"], initial_state="STAGED", order="table_name",
    fields=[F("batch_id", "Batch", ref="batches", listed=False), F("table_name", "Table", options=list(imp.TABLES)), F("source_key", "Source key"), F("classification", "Class", required=False), F("inferred_approval", "Approval inferred", "bool", listed=False),
            F("row_digest", "Digest", listed=False)],
    extra=_source_extra, actions=[Action("classify", "Classify", _classify, states=["STAGED", "CLASSIFIED", "HELD"], api="API-MIG-009")]))


# ─── Crosswalks ────────────────────────────────────────────────────────────
async def _walk_create(ctx: Ctx, data: dict) -> None:
    source = await ctx.get(SourceRow, data["source_row_id"], "source_row_id")
    data["target_table"] = imp.TABLES[source.table_name][1]


async def _bind(ctx: Ctx, row: Crosswalk, p: dict) -> dict:
    imp.check_window()
    source = await ctx.get(SourceRow, row.source_row_id, "source_row_id")
    walk = await imp.load_row(ctx.db, ctx.tenant.id, source, row)
    if walk is None:
        await ctx.fail_after_saving(conflict("ROW_HELD", "This row cannot be loaded. See the exceptions.", "ជួរនេះមិនអាចផ្ទុកបានទេ។ សូមមើលករណីលើកលែង។"))
    return {"namespace": source.table_name, "source_key": source.source_key, "target_id": row.target_id}


register(Resource(
    path="crosswalks", module="mig", model=Crosswalk, title="Crosswalks", ui="UI-MIG-03", api=10, purpose="Namespace each source key by table before assigning UUIDs.",
    label=lambda r: f"{r.target_table} · {(r.target_id or '')[:8]}", search=["target_table", "target_id"], patch=False, states=["DRAFT", "BOUND"], duplicate="DUPLICATE_CROSSWALK",
    fields=[F("source_row_id", "Source row", ref="source-rows"), F("target_table", "Target table", write=False), F("target_id", "Target record", required=False, write=False)],
    before_create=_walk_create, actions=[Action("bind", "Bind", _bind, states=["DRAFT"], api="API-MIG-014", help="Creates the new record of this source row.")]))


# ─── Exceptions ────────────────────────────────────────────────────────────
async def _exception_created(ctx: Ctx, row: MigrationException) -> None:
    source = await ctx.get(SourceRow, row.source_row_id, "source_row_id")
    if source.state == "LOADED":
        raise conflict("INVALID_STATE", "This row is loaded already.", "ជួរនេះត្រូវបានផ្ទុករួចហើយ។")
    source.state = "HELD"


async def _resolve(ctx: Ctx, row: MigrationException, p: dict) -> dict:
    """FR-107: link an existing parent or keep the row out. No customer is ever invented."""
    source = await ctx.get(SourceRow, row.source_row_id, "source_row_id")
    row.resolution = p["resolution"]
    if p["decision"] == "KEEP_HELD":
        row.state = "KEPT_HELD"
        return {"row_state": source.state}
    parent = await ctx.get(SourceRow, p.get("linked_row_id"), "linked_row_id")
    if source.table_name not in imp.PARENTS or parent.table_name != imp.PARENTS[source.table_name][1]:
        raise unprocessable("WRONG_PARENT", "The linked row is in another table than the parent", "ជួរដែលភ្ជាប់ស្ថិតនៅក្នុងតារាងផ្សេង", [{"field": "linked_row_id"}])
    row.linked_row_id, row.state = parent.id, "RESOLVED"
    await ctx.db.flush()
    await imp.classify(ctx.db, source)
    return {"row_state": source.state}


register(Resource(
    path="exceptions", module="mig", model=MigrationException, title="Exceptions", ui="UI-MIG-04", api=15, purpose="Quarantine a broken reference without inventing a customer.",
    label=lambda r: r.reason[:80], search=["reason", "resolution"], states=["DRAFT", "RESOLVED", "KEPT_HELD"],
    fields=[F("source_row_id", "Source row", ref="source-rows", edit=False), F("reason", "Reason", "long"), F("resolution", "Resolution", "long", required=False, write=False), F("linked_row_id", "Linked parent", ref="source-rows", required=False, write=False, listed=False)],
    after_create=_exception_created,
    actions=[Action("resolve", "Resolve", _resolve, states=["DRAFT"], api="API-MIG-019", params=[F("decision", "Decision", options=["LINK_PARENT", "KEEP_HELD"]), F("resolution", "Reason of the decision", "long"), F("linked_row_id", "Parent row", ref="source-rows", required=False)])]))


# ─── Reconciliations ───────────────────────────────────────────────────────
async def _count_new(ctx: Ctx, data: dict) -> None:
    batch = await ctx.get(Batch, data["batch_id"], "batch_id")
    if data["table_name"] not in (batch.row_counts or {}):
        raise unprocessable("ERR_VALIDATION_FAILED", "This table is not in the batch", "តារាងនេះមិនមានក្នុងបាច់ទេ", [{"field": "table_name"}])


async def _counted(ctx: Ctx, row: Reconciliation) -> None:
    await imp.count(ctx.db, row, await ctx.get(Batch, row.batch_id, "batch_id"))
    await ctx.db.flush()


async def _signoff(ctx: Ctx, row: Reconciliation, p: dict) -> dict:
    await _counted(ctx, row)
    if row.loaded_count + row.held_count != row.staged_count:
        raise conflict("NOT_BALANCED", f"{row.loaded_count} loaded and {row.held_count} held are not {row.staged_count} staged.", "ចំនួនដែលបានផ្ទុក និងដែលរក្សាទុកមិនស្មើចំនួនប្រភពទេ។",
                       {"staged": row.staged_count, "loaded": row.loaded_count, "held": row.held_count})
    row.state = "SIGNED"
    return {"staged": row.staged_count, "loaded": row.loaded_count, "held": row.held_count}


register(Resource(
    path="reconciliations", module="mig", model=Reconciliation, title="Reconciliations", ui="UI-MIG-05", api=20, purpose="Balance imported and held rows for each source table.",
    label=lambda r: r.table_name, search=["table_name"], patch=False, states=["DRAFT", "SIGNED"], duplicate="DUPLICATE_RECONCILIATION", order="table_name",
    fields=[F("batch_id", "Batch", ref="batches"), F("table_name", "Table", options=list(imp.TABLES)), F("staged_count", "Staged", "int", write=False), F("loaded_count", "Loaded", "int", write=False), F("held_count", "Held", "int", write=False)],
    before_create=_count_new, after_create=_counted,
    actions=[Action("signoff", "Sign off", _signoff, states=["DRAFT"], api="API-MIG-024", help="Counts again: loaded and held rows must add up to the staged ones.")]))

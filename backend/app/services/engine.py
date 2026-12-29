"""One way of working for all resources of the SRS (Section 15).

A `Resource` names the table, its fields and its controlled action. From that `build_router` makes the endpoints
list, create, get, update and the action, always with the same checks and in the same order:

    right -> input -> authority still writable -> same Idempotency-Key seen before? -> lock row -> row_version
    -> state -> rules of the module -> audit entry and chained event -> commit

Rules live in app/resources/<module>.py. `python -m app.export_resources` writes the same definitions for the screens.
"""
import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Awaitable, Callable, Optional

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, create_model, field_validator
from sqlalchemy import String, cast, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, require_permission
from app.core.security import request_mark
from app.core.exceptions import AppException, conflict, forbidden, not_found, unprocessable
from app.models.auth import IdempotencyKey, User
from app.models.base import as_utc, utc_now
from app.schemas.common import ok
from app.services.common import in_parts, json_safe, paginate, record_audit_log


# ─── Definitions ───────────────────────────────────────────────────────────
@dataclass
class F:
    """One field. kind: text, long, day, time, int, bool, tags (list of texts), map (text -> text), email."""

    name: str
    label: str
    kind: str = "text"
    required: bool = True
    ref: Optional[str] = None                 # path of the resource it points at
    options: Optional[list[str]] = None
    pattern: Optional[str] = None
    max: int = 200
    min: Optional[int] = None
    help: str = ""
    default: Any = None
    listed: bool = True                       # column in the list
    write: bool = True                        # may be sent by the client on create
    edit: bool = True                         # may be changed later
    within: Optional[str] = None              # only choices whose parent is the value of this other field
    secret: bool = False                      # may be sent, is never given back

    def annotation(self, required: bool) -> tuple[Any, Any]:
        base: Any = {"text": str, "long": str, "email": str, "day": date, "time": AwareDatetime, "int": int, "bool": bool,
                     "tags": list[str], "map": dict[str, str], "days": list[int]}[self.kind]
        limits: dict[str, Any] = {}
        if self.ref:
            base = uuid.UUID
        elif base is str:
            limits = {"max_length": 4000 if self.kind == "long" else self.max, "min_length": 1 if required else 0}
            if self.kind == "email":
                limits["pattern"] = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
            if self.options:
                limits["pattern"] = "^(" + "|".join(map(re.escape, self.options)) + ")$"
            if self.pattern:
                limits["pattern"] = self.pattern
        elif base is int:
            limits = {"ge": self.min if self.min is not None else 0, "le": 1_000_000}
        elif self.kind in ("tags", "days"):
            limits = {"max_length": 200}
        default = self.default if self.default is not None else (False if base is bool else None)
        if required and base is not bool and self.default is None:
            return base, Field(..., **limits)
        return Optional[base], Field(default, **limits)


@dataclass
class Ctx:
    db: AsyncSession
    me: CurrentUser
    request: Request

    @property
    def tenant(self):
        return self.me.tenant

    def today(self) -> date:
        return self.me.today()

    async def get(self, model, record_id: Any, name: str):
        """A record of the own authority. One of another authority does not exist for the caller."""
        row = (await self.db.execute(select(model).where(model.id == record_id))).scalar_one_or_none() if record_id else None
        if row is None:
            raise unprocessable("UNKNOWN_REFERENCE", f"{name} was not found in this authority", f"រកមិនឃើញ {name} ក្នុងអាជ្ញាធរនេះ", [{"field": name}])
        return row

    async def fail_after_saving(self, error: AppException) -> None:
        """For refusals that must leave a trace, e.g. a case that now waits for review."""
        await self.db.commit()
        raise error


Handler = Callable[[Ctx, Any, dict[str, Any]], Awaitable[Optional[dict[str, Any]]]]


@dataclass
class Action:
    name: str
    label: str
    run: Handler
    letter: str = "M"
    params: list[F] = field(default_factory=list)
    states: Optional[list[str]] = None        # None: in every state
    api: str = ""
    help: str = ""
    keep_answer: bool = True                  # False: the answer holds a one-time secret and is never stored
    recovery: bool = False                    # allowed while the authority is read-only
    counter: bool = False                     # two people may do it at the same time, one after the other: no row_version check
    again: Optional[Callable[[Any], Optional[dict]]] = None   # the answer for a record on which it was done already


@dataclass
class Resource:
    path: str
    module: str
    model: Any
    title: str
    purpose: str
    ui: str
    api: int                                  # number of the first endpoint: 1 -> API-GEO-001
    fields: list[F]
    actions: list[Action]
    label: Callable[[Any], str]
    search: list[str]
    editable: Optional[list[str]] = field(default_factory=lambda: ["DRAFT"])   # states in which PATCH works; None: always
    patch: bool = True
    creatable: bool = True                    # False: only the responsible service creates rows (SRS 15.1)
    before_create: Optional[Callable[[Ctx, dict], Awaitable[None]]] = None
    before_update: Optional[Callable[[Ctx, Any, dict], Awaitable[None]]] = None
    after_create: Optional[Callable[[Ctx, Any], Awaitable[None]]] = None
    extra: Optional[Callable[[Ctx, Any], Awaitable[dict]]] = None      # more facts for the detail view
    hide: Optional[Callable[[CurrentUser, Any, dict], None]] = None    # masks values this person may not see
    recovery: bool = False
    append_only: bool = False
    scope: Optional[Callable[[CurrentUser], Any]] = None      # further condition on every read, e.g. only the own authority
    place: Optional[Callable[[Any], Any]] = None              # records of a district: gets the villages of the person, gives the condition
    find: Optional[Callable[[str], Any]] = None               # further places in which the search looks, gets the LIKE text
    exact: str = ""                       # the number people look for: when it exists as typed, the search shows only that (NFR-26)
    duplicate: str = "DUPLICATE_RECORD"
    parent: Optional[str] = None              # field that selects the parent in choices
    initial_state: str = "DRAFT"
    states: list[str] = field(default_factory=list)
    order: str = "-created_at"

    @property
    def prefix(self) -> str:
        return f"API-{self.module.upper()}"

    @property
    def entity(self) -> str:
        return self.path.replace("-", "_")


RESOURCES: dict[str, Resource] = {}
# Tables that phase 1 only points at: path -> (module, model, label, search columns)
LOOKUPS: dict[str, tuple[str, Any, Callable[[Any], str], list[str]]] = {}


def register(*items: Resource) -> None:
    for item in items:
        RESOURCES[item.path] = item


def lookup_of(path: str) -> tuple[str, Any, Callable[[Any], str], list[str]]:
    if path in RESOURCES:
        r = RESOURCES[path]
        return r.module, r.model, r.label, r.search
    return LOOKUPS[path]


# ─── Reading ───────────────────────────────────────────────────────────────
def plain(value: Any) -> Any:
    if isinstance(value, datetime):
        return as_utc(value).isoformat()
    if isinstance(value, Decimal):        # 10.12500000 -> 10.125, 10.1 -> 10.10, 40000.0000 -> 40000
        whole, _, rest = f"{value:f}".partition(".")
        rest = rest.rstrip("0")
        return f"{whole}.{rest.ljust(2, '0')}" if rest else whole
    if isinstance(value, (uuid.UUID, date)):
        return str(value)
    return value


def knows_applicants(me: CurrentUser) -> bool:
    return me.has_permission("cus", "V") or me.has_permission("lic", "M")


async def labels_for(ctx: Ctx, fields: list[F], rows: list[Any]) -> dict[str, dict[Any, str]]:
    found: dict[str, dict[Any, str]] = {}
    for f in fields:
        if not f.ref:
            continue
        module, model, label, _ = lookup_of(f.ref)
        ids = {getattr(r, f.name, None) for r in rows} - {None}
        names: dict[Any, str] = {}
        for part in in_parts(ids):
            for row in (await ctx.db.execute(select(model).where(model.id.in_(part)))).scalars():
                names[row.id] = label(row)
        # Names of applicants stay with the people who work on their cases (SRS 16.6)
        if f.ref == "customers" and not knows_applicants(ctx.me):
            names = {k: f"#{str(k)[:8]}" for k in names}
        found[f.name] = names
    return found


async def serialize(ctx: Ctx, res: Resource, rows: list[Any], detail: bool = False) -> list[dict[str, Any]]:
    labels = await labels_for(ctx, res.fields, rows)
    people = {getattr(r, n, None) for r in rows for n in ("created_by", "decided_by")} - {None} if detail else set()
    names = {u.id: u.username for u in (await ctx.db.execute(select(User).where(User.id.in_(people)))).scalars()} if people else {}
    out = []
    for row in rows:
        item: dict[str, Any] = {"id": str(row.id), "label": res.label(row), "state": getattr(row, "state", None), "row_version": getattr(row, "row_version", 1),
                                "created_at": plain(row.created_at), "updated_at": plain(getattr(row, "updated_at", row.created_at))}
        for f in res.fields:
            if f.secret:
                continue
            value = getattr(row, f.name, None)
            item[f.name] = plain(value)
            if f.ref:
                item[f"{f.name}_label"] = labels[f.name].get(value)
        if detail:
            item["created_by"], item["decided_by"] = names.get(getattr(row, "created_by", None)), names.get(getattr(row, "decided_by", None))
            item["decided_at"] = plain(getattr(row, "decided_at", None))
            if res.extra:
                item["extra"] = await res.extra(ctx, row)
        if res.hide:
            res.hide(ctx.me, row, item)
        out.append(item)
    return out


# ─── Writing ───────────────────────────────────────────────────────────────
def payload_hash(body: Any) -> str:
    return request_mark(json.dumps(body, sort_keys=True, default=str, ensure_ascii=False))


async def write(ctx: Ctx, operation: str, body: Any, work: Callable[[], Awaitable[Any]], *, status: int = 200, keep_answer: bool = True, recovery: bool = False):
    """Runs one state-changing request once. `work` returns the data of the answer; everything is one transaction."""
    db, me, key = ctx.db, ctx.me, (ctx.request.headers.get("Idempotency-Key") or "").strip()[:100]
    if me.tenant.read_only and not recovery:
        raise AppException(503, "WRITER_UNAVAILABLE", "This authority is read-only until its recovery is reconciled.", "អាជ្ញាធរនេះអាចអានបានតែប៉ុណ្ណោះ រហូតដល់ការស្តារត្រូវបានផ្ទៀងផ្ទាត់។")
    body_hash = payload_hash(body)
    if key:
        seen = (await db.execute(select(IdempotencyKey).where(IdempotencyKey.actor_id == me.id, IdempotencyKey.operation == operation, IdempotencyKey.key == key))).scalar_one_or_none()
        if seen and as_utc(seen.created_at) < utc_now() - timedelta(hours=24):
            await db.delete(seen)
            await db.flush()
        elif seen:
            if seen.payload_hash != body_hash:
                raise conflict("IDEMPOTENCY_KEY_REUSED", "This key was used before with other content.", "សោនេះធ្លាប់ប្រើជាមួយខ្លឹមសារផ្សេង។")
            return JSONResponse(status_code=seen.status_code, content=seen.response, headers={"Idempotent-Replay": "true"})
    try:
        answer = ok(await work())
        if key:
            stored = answer if keep_answer else ok({"replayed": True})
            db.add(IdempotencyKey(actor_id=me.id, operation=operation, key=key, payload_hash=body_hash, status_code=status, response=json.loads(json.dumps(stored, default=str))))
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise conflict("DUPLICATE_RECORD", "A record with the same reference already exists.", "មានកំណត់ត្រាដែលមានលេខយោងដូចគ្នារួចហើយ។") from exc
    return JSONResponse(status_code=status, content=json.loads(json.dumps(answer, default=str)))


async def audit(ctx: Ctx, res_entity: str, action: str, row: Any, before: Optional[dict] = None, after: Optional[dict] = None) -> None:
    await record_audit_log(ctx.db, user_id=ctx.me.id, role_code=ctx.me.role_code[:40], client_ip=get_client_ip(ctx.request), endpoint=ctx.request.url.path[:200],
                           action=action.upper()[:30], entity_type=res_entity, entity_id=str(row.id), old_values=before, new_values=after, actor_ref=ctx.me.username)


def visible(res: Resource, me: CurrentUser, letter: str = "V"):
    """The records on which this person may use the right `letter`."""
    stmt, condition = select(res.model), res.scope(me) if res.scope else None
    if condition is not None:
        stmt = stmt.where(condition)
    region = me.region(res.module, letter, res.path) if res.place else None
    return stmt if region is None else stmt.where(res.place(region))


def matching(model, columns: list[str], text: str, find: Optional[Callable[[str], Any]] = None):
    like = "%" + text.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_") + "%"
    return or_(*[cast(getattr(model, c), String).ilike(like, escape="\\") for c in columns], *([find(like)] if find else []))


async def check_place(ctx: Ctx, res: Resource, row: Any, letter: str) -> None:
    """A new or changed record must still lie in a district of this person."""
    if res.place and ctx.me.region(res.module, letter, res.path) is not None:
        if (await ctx.db.execute(visible(res, ctx.me, letter).where(res.model.id == row.id))).scalar_one_or_none() is None:
            raise AppException(403, "OUTSIDE_DISTRICT", "This place is outside the district of your grant.", "ទីតាំងនេះស្ថិតនៅក្រៅស្រុកដែលអ្នកមានសិទ្ធិ។")


async def locked(ctx: Ctx, res: Resource, record_id: uuid.UUID, letter: str = "V"):
    stmt = visible(res, ctx.me, letter).where(res.model.id == record_id).execution_options(populate_existing=True)
    row = (await ctx.db.execute(stmt if res.append_only else stmt.with_for_update())).scalar_one_or_none()
    if row is None:
        raise not_found(res.title)
    return row


def check_version(row: Any, version: int) -> None:
    if row.row_version != version:
        raise conflict("STALE_VERSION", "Somebody else changed this record. Compare with the latest version and try again.",
                       "មាននរណាម្នាក់បានកែកំណត់ត្រានេះ។ សូមប្រៀបធៀបជាមួយកំណែចុងក្រោយ ហើយព្យាយាមម្តងទៀត។", {"row_version": row.row_version})


def invalid_state(row: Any, allowed: list[str]) -> AppException:
    return conflict("INVALID_STATE", f"This is not possible while the record is {row.state}.", "មិនអាចធ្វើបានក្នុងស្ថានភាពបច្ចុប្បន្ននៃកំណត់ត្រានេះទេ។", {"state": row.state, "allowed": allowed})


async def check_refs(ctx: Ctx, fields: list[F], data: dict[str, Any]) -> None:
    for f in fields:
        if f.ref and data.get(f.name):
            res, model = RESOURCES.get(f.ref), lookup_of(f.ref)[1]
            known = res is None or await ctx.db.scalar(visible(res, ctx.me).with_only_columns(model.id).where(model.id == data[f.name]))
            await ctx.get(model, data[f.name] if known else None, f.name)


# ─── Endpoints ─────────────────────────────────────────────────────────────
class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

    @field_validator("*", mode="before")
    @classmethod
    def _no_blanks(cls, value):
        if isinstance(value, str) and value and not value.strip():
            raise ValueError("Enter a value")
        return None if value == "" else value


def _model(name: str, fields: list[F], partial: bool = False, **extra) -> type[BaseModel]:
    return create_model(name, __base__=_Strict, **{f.name: f.annotation(f.required and not partial) for f in fields}, **extra)


def build_router(res: Resource) -> APIRouter:
    router = APIRouter(prefix=f"/{res.path}", tags=[res.title])
    model, entity = res.model, res.entity
    name = "".join(p.title() for p in res.path.split("-"))
    writable = [f for f in res.fields if f.write]
    Create = _model(f"{name}Create", writable)
    Update = _model(f"{name}Update", [f for f in writable if f.edit], partial=True, row_version=(int, Field(..., ge=1)))
    columns = {f.name: getattr(model, f.name) for f in res.fields if hasattr(model, f.name)}
    sortable = {**{k: v for k, v in columns.items() if next(f for f in res.fields if f.name == k).kind not in ("tags", "map", "days")},
                "created_at": model.created_at, **({"state": model.state} if not res.append_only else {})}

    @router.get("", summary=f"{res.prefix}-{res.api:03d}: list {res.title.lower()}")
    async def list_rows(
        request: Request, q: str = Query("", max_length=200), state: str = "", sort: str = Query(res.order, max_length=60),
        page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100),
        me: CurrentUser = Depends(require_permission(res.module, "view")), db: AsyncSession = Depends(get_db),
    ):
        ctx, stmt = Ctx(db, me, request), visible(res, me)
        text = q.strip()
        if text:
            try:
                stmt = stmt.where(model.id == uuid.UUID(text))     # the reference of a record finds only that record
            except ValueError:
                number = columns[res.exact] == text if res.exact else None
                known = number is not None and await db.scalar(visible(res, me).with_only_columns(model.id).where(number).limit(1))
                stmt = stmt.where(number if known else matching(model, res.search, text, res.find))
        if state and not res.append_only:
            stmt = stmt.where(model.state == state)
        for f in res.fields:
            value = request.query_params.get(f.name)
            if value and f.name in columns and (f.ref or f.options or f.kind == "bool" or f.name == res.exact):
                try:
                    stmt = stmt.where(columns[f.name] == (uuid.UUID(value) if f.ref else value == "true" if f.kind == "bool" else value))
                except ValueError:
                    raise unprocessable("ERR_VALIDATION_FAILED", "Input validation failed", details=[{"field": f.name}])
        column = sortable.get(sort.lstrip("-"), model.created_at)
        stmt = stmt.order_by(column.desc() if sort.startswith("-") else column.asc(), model.id)
        rows, total, page, page_size = await paginate(db, stmt, page, page_size)
        return ok(await serialize(ctx, res, rows), page=page, page_size=page_size, total=total)

    @router.post("", status_code=201, summary=f"{res.prefix}-{res.api + 1:03d}: create {res.title.lower()}")
    async def create_row(payload: Create, request: Request, me: CurrentUser = Depends(require_permission(res.module, "create", res.path)), db: AsyncSession = Depends(get_db)):  # type: ignore[valid-type]
        if not res.creatable:
            raise forbidden("Only the system itself writes these records")
        ctx, data = Ctx(db, me, request), payload.model_dump()

        async def work():
            await check_refs(ctx, writable, data)
            if res.before_create:
                await res.before_create(ctx, data)
            row = model(**{"state": res.initial_state, **{k: v for k, v in data.items() if hasattr(model, k)}})
            db.add(row)
            try:
                await db.flush()
            except IntegrityError as exc:
                await db.rollback()
                raise conflict(res.duplicate, "A record with the same reference already exists.", "មានកំណត់ត្រាដែលមានលេខយោងដូចគ្នារួចហើយ។") from exc
            if res.after_create:
                await res.after_create(ctx, row)
            await check_place(ctx, res, row, "C")
            await audit(ctx, entity, "CREATE", row, after=data)
            return (await serialize(ctx, res, [row], detail=True))[0]

        return await write(ctx, f"create {res.path}", data, work, status=201, recovery=res.recovery)

    @router.get("/{record_id}", summary=f"{res.prefix}-{res.api + 2:03d}: one {res.title.lower()}")
    async def get_row(record_id: uuid.UUID, request: Request, me: CurrentUser = Depends(require_permission(res.module, "view")), db: AsyncSession = Depends(get_db)):
        row = (await db.execute(visible(res, me).where(model.id == record_id))).scalar_one_or_none()
        if row is None:
            raise not_found(res.title)
        return ok((await serialize(Ctx(db, me, request), res, [row], detail=True))[0])

    if res.patch:
        @router.patch("/{record_id}", summary=f"{res.prefix}-{res.api + 3:03d}: update {res.title.lower()}")
        async def update_row(record_id: uuid.UUID, payload: Update, request: Request, me: CurrentUser = Depends(require_permission(res.module, "update", res.path)), db: AsyncSession = Depends(get_db)):  # type: ignore[valid-type]
            ctx, data = Ctx(db, me, request), payload.model_dump(exclude_unset=True)
            version = data.pop("row_version")
            for f in writable:
                if f.required and f.name in data and data[f.name] is None:
                    raise unprocessable("ERR_VALIDATION_FAILED", "Input validation failed", details=[{"field": f.name}])

            async def work():
                row = await locked(ctx, res, record_id, "U")
                check_version(row, version)
                if res.editable is not None and row.state not in res.editable:
                    raise invalid_state(row, res.editable)
                await check_refs(ctx, writable, data)
                if res.before_update:
                    await res.before_update(ctx, row, data)
                before = {k: plain(getattr(row, k)) for k in data if hasattr(row, k)}
                for k, v in data.items():
                    if hasattr(row, k):
                        setattr(row, k, v)
                try:
                    await db.flush()
                except IntegrityError as exc:
                    await db.rollback()
                    raise conflict(res.duplicate, "A record with the same reference already exists.", "មានកំណត់ត្រាដែលមានលេខយោងដូចគ្នារួចហើយ។") from exc
                await check_place(ctx, res, row, "U")
                await audit(ctx, entity, "UPDATE", row, before, data)
                return (await serialize(ctx, res, [row], detail=True))[0]

            return await write(ctx, f"update {res.path}/{record_id}", {**data, "row_version": version}, work, recovery=res.recovery)

    for action in res.actions:
        _add_action(router, res, action, name)
    return router


def _add_action(router: APIRouter, res: Resource, action: Action, name: str) -> None:
    title = "".join(p.title() for p in action.name.split("-"))
    Params = _model(f"{name}{title}Parameters", action.params)
    needs = any(f.required and f.default is None and f.kind != "bool" for f in action.params)
    Body = create_model(f"{name}{title}Request", __base__=_Strict, row_version=(int, Field(..., ge=1)),
                        parameters=(Params, ...) if needs else (Params, Field(default_factory=Params)))

    @router.post(f"/{{record_id}}/{action.name}", summary=f"{action.api or 'Extension'}: {action.label}", name=f"{res.entity}_{action.name}")
    async def act(record_id: uuid.UUID, payload: Body, request: Request, me: CurrentUser = Depends(require_permission(res.module, action.letter, res.path)), db: AsyncSession = Depends(get_db)):  # type: ignore[valid-type]
        ctx, params = Ctx(db, me, request), payload.parameters.model_dump()

        async def work():
            row = await locked(ctx, res, record_id, action.letter)
            earlier = action.again(row) if action.again else None
            if earlier is not None:
                return {**(await serialize(ctx, res, [row], detail=True))[0], "outcome": earlier}
            if not action.counter:
                check_version(row, payload.row_version)
            if action.states is not None and row.state not in action.states:
                raise invalid_state(row, action.states)
            await check_refs(ctx, action.params, params)
            before = {"state": row.state}
            outcome = await action.run(ctx, row, params) or {}
            row.decided_by, row.decided_at = me.id, utc_now()
            await db.flush()
            # `private` values reach the caller but no log
            await audit(ctx, res.entity, action.name, row, before, {"state": row.state, **{k: v for k, v in outcome.items() if k != "private"}})
            return {**(await serialize(ctx, res, [row], detail=True))[0], "outcome": outcome}

        body = {"parameters": json_safe(params) if not action.keep_answer else params, "row_version": payload.row_version}
        return await write(ctx, f"{action.name} {res.path}/{record_id}", body, work, keep_answer=action.keep_answer, recovery=action.recovery or res.recovery)


# ─── Choices for forms ─────────────────────────────────────────────────────
lookups = APIRouter(prefix="/lookups", tags=["Choices"])


def may_choose(me: CurrentUser, path: str) -> bool:
    """Whoever may see the list, or fills in a form that points at it."""
    if me.has_permission(lookup_of(path)[0], "V"):
        return True
    for res in RESOURCES.values():
        forms = [("C", res.fields)] + [(a.letter, a.params) for a in res.actions]
        if any(f.ref == path for letter, fields in forms for f in fields if me.has_permission(res.module, letter, res.path)):
            return True
    return False


@lookups.get("/{path}")
async def choices(path: str, request: Request, q: str = Query("", max_length=100), parent: Optional[uuid.UUID] = None, limit: int = Query(50, ge=1, le=200),
                  me: CurrentUser = Depends(require_permission("notifications", "view")), db: AsyncSession = Depends(get_db)):
    if path not in RESOURCES and path not in LOOKUPS:
        raise not_found("List")
    if not may_choose(me, path):
        raise forbidden()
    _, model, label, search = lookup_of(path)
    res = RESOURCES.get(path)
    stmt = (visible(RESOURCES[path], me) if path in RESOURCES else select(model)).order_by(model.created_at.desc()).limit(limit)
    if q.strip():
        stmt = stmt.where(matching(model, search, q.strip(), res.find if res else None))
    if parent and res and res.parent:
        stmt = stmt.where(getattr(model, res.parent) == parent)
    return ok([{"id": str(r.id), "label": label(r), "state": getattr(r, "state", None)} for r in (await db.execute(stmt)).scalars()])

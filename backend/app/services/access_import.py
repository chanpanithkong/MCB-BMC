"""Moves the old Access database over (SRS Appendix L): stage, classify, load, compare. Nothing is guessed: a row whose
parent is missing is held with an exception, a letter with status 0 stays a letter without a proven approval."""
import asyncio
import hashlib
import io
import json
import re
import shutil
import tempfile
import uuid
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

from openpyxl import load_workbook
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException, conflict, unprocessable
from app.core.security import data_cipher, match_key, number_hint
from app.models.auth import User
from app.models.geography import Commune, District, Province, Village
from app.models.licensing import Address, Company, Customer, DuplicateCase, Identity, Letter, LetterSnapshot, NumberSeries, OperationYear, Store
from app.models.migration import Batch, Crosswalk, MigrationException, Reconciliation, SourceRow

# Only these columns ever reach the staging area. `password` and `Ethnicity` are left out on purpose.
_GEO = "details"
TABLES: dict[str, tuple[str, str, set[str]]] = {      # table -> (key column, target table, allowed columns), in load order
    "tbprovinces": ("branchcode", "provinces", {"branchcode", "province", "provincekh", _GEO}),
    "tbdistricts": ("did", "districts", {"did", "district", "districtkh", _GEO, "branchcode", "detailen"}),
    "tbcommunes": ("cid", "communes", {"cid", "commune", "communekh", _GEO, "did"}),
    "tbvillages": ("vid", "villages", {"vid", "village", "villagekh", "cid", _GEO}),
    "tboperationyear": ("id", "operation_years", {"id", "operationyear", "description"}),
    "tbusers": ("uid", "users", {"uid", "username", "usernameen", "lastname", "firstname", "gender", "position", "division", "phonenumber"}),
    "tbcustomers": ("cid", "customers", {"cid", "nid", "lastnamekh", "firstnamekh", "lastnameen", "firstnameen", "gender", "dob", "bvillage", "bcommune", "bdistrict", "bprovince", "cvillage", "ccommune",
                                         "cdistrict", "cprovince", "phonenumber", "nationality", "chomeno", "cstreetno", "cgroupno", "description"}),
    "tbletters": ("lid", "letters", {"lid", "cid", "letterno", "dateen", "datekh", "status", "companyname", "storenoen", "storenokh", "villagekh", "communekh", "districtkh", "provincekh", "villageen", "communeen",
                                     "districten", "provinceen", "descriptionen", "descriptionkh", "licenceyear", "oldletterno"}),
}
PARENTS = {"tbdistricts": ("branchcode", "tbprovinces"), "tbcommunes": ("did", "tbdistricts"), "tbvillages": ("cid", "tbcommunes"), "tbletters": ("cid", "tbcustomers")}
MAX_BYTES = 200 * 1024 * 1024


def check_window() -> None:
    s = get_settings()
    if not s.ACCESS_IMPORT_ENABLED:
        raise AppException(403, "IMPORT_DISABLED", "The migration window is closed (ACCESS_IMPORT_ENABLED).", "រយៈពេលផ្ទេរទិន្នន័យត្រូវបានបិទ។")
    if not s.DATA_ENCRYPTION_KEY:
        raise AppException(503, "NO_ENCRYPTION_KEY", "DATA_ENCRYPTION_KEY is not set, so nothing can be staged.", "មិនទាន់កំណត់សោអ៊ិនគ្រីបទេ។")


def stored_file(digest: str) -> Path:
    return Path(get_settings().UPLOAD_DIR) / "migration" / f"{digest}.enc"


async def receive(db: AsyncSession, data: bytes, name: str, captured_at: datetime) -> tuple[Batch, bool]:
    """FR-101: the same bytes always lead to the same batch."""
    check_window()
    if not data or len(data) > MAX_BYTES:
        raise unprocessable("ERR_VALIDATION_FAILED", "The file is empty or larger than 200 MB", "ឯកសារទទេ ឬធំជាង 200 MB", [{"field": "file"}])
    suffix = Path(name).suffix.lower()
    if suffix not in (".accdb", ".mdb", ".json", ".xlsx"):
        raise unprocessable("ERR_VALIDATION_FAILED", "Choose an .accdb, .mdb, .json or .xlsx file", "សូមជ្រើសរើសឯកសារ .accdb, .mdb, .json ឬ .xlsx", [{"field": "file"}])
    digest = hashlib.sha256(data).hexdigest()
    known = (await db.execute(select(Batch).where(Batch.file_digest == digest))).scalar_one_or_none()
    if known:
        return known, False
    path = stored_file(digest)
    path.parent.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(lambda: path.write_bytes(data_cipher().encrypt(data)))
    batch = Batch(file_digest=digest, captured_at=captured_at, source_name=Path(name).name[:200], row_counts={}, state="DRAFT")
    db.add(batch)
    await db.flush()
    return batch, True


# ─── Reading the file ──────────────────────────────────────────────────────
def _text(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, datetime):
        value = value.date() if value.time() == datetime.min.time() else value
    text = str(value).strip()
    return text or None


def _read_access(data: bytes) -> dict[str, list[dict[str, Any]]]:
    import subprocess

    if not shutil.which("mdb-json"):
        raise unprocessable("ERR_VALIDATION_FAILED", "Access files are read in the Docker installation only (mdbtools). Use .json or .xlsx here.", "ឯកសារ Access អាចអានបានតែក្នុង Docker ប៉ុណ្ណោះ", [{"field": "file"}])
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "source.accdb"
        file.write_bytes(data)

        def run(*args: str) -> str:
            return subprocess.run(args, capture_output=True, check=True, timeout=300).stdout.decode("utf-8")

        try:
            present = {n.lower(): n for n in run("mdb-tables", "-1", str(file)).splitlines() if n.strip()}
            return {t: [json.loads(line) for line in run("mdb-json", "-D", "%Y-%m-%d", "-T", "%Y-%m-%d %H:%M:%S", str(file), present[t]).splitlines() if line.strip()] for t in TABLES if t in present}
        except (subprocess.SubprocessError, ValueError) as exc:
            raise unprocessable("UNREADABLE_FILE", "The Access file cannot be read. Remove its password and try again.", "មិនអាចអានឯកសារ Access បានទេ", [{"field": "file"}]) from exc


def read_tables(data: bytes, name: str) -> dict[str, list[dict[str, Any]]]:
    suffix = Path(name).suffix.lower()
    try:
        if suffix == ".json":
            raw = json.loads(data.decode("utf-8-sig"))
        elif suffix == ".xlsx":
            book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            raw = {}
            for sheet in book.worksheets:
                lines = list(sheet.iter_rows(values_only=True))
                heads = [str(h or "").strip() for h in lines[0]] if lines else []
                raw[sheet.title] = [dict(zip(heads, line)) for line in lines[1:] if any(v is not None for v in line)]
        else:
            raw = _read_access(data)
        found: dict[str, list[dict[str, Any]]] = {}
        for table, rows in raw.items():
            spec = TABLES.get(str(table).strip().lower())
            if spec:
                found[str(table).strip().lower()] = [{k: v for k, v in ((str(c).strip().lower(), _text(x)) for c, x in row.items()) if k in spec[2] and v is not None} for row in rows]
        return found
    except AppException:
        raise
    except Exception as exc:
        raise unprocessable("UNREADABLE_FILE", "The file cannot be read", "មិនអាចអានឯកសារបានទេ", [{"field": "file"}]) from exc


async def stage(db: AsyncSession, batch: Batch) -> dict[str, int]:
    check_window()
    path = stored_file(batch.file_digest)
    if not path.exists():
        raise conflict("FILE_MISSING", "The uploaded file is gone. Upload it again.", "ឯកសារដែលបានផ្ទុកឡើងបាត់ហើយ។ សូមផ្ទុកម្តងទៀត។")
    data = await asyncio.to_thread(lambda: data_cipher().decrypt(path.read_bytes()))
    tables = await asyncio.to_thread(read_tables, data, batch.source_name)
    if not tables:
        raise unprocessable("UNREADABLE_FILE", "None of the eight known tables is in this file", "ឯកសារនេះមិនមានតារាងដែលស្គាល់ទេ", [{"field": "file"}])
    cipher = data_cipher()
    counts: dict[str, int] = {}
    for table in TABLES:
        rows, seen = tables.get(table, []), Counter()
        for at, row in enumerate(rows, 1):
            key = row.get(TABLES[table][0]) or f"row-{at}"
            seen[key] += 1
            text = json.dumps(row, sort_keys=True, ensure_ascii=False)
            db.add(SourceRow(batch_id=batch.id, table_name=table, source_key=(key if seen[key] == 1 else f"{key}~{seen[key]}")[:100], row_digest=hashlib.sha256(text.encode()).hexdigest(),
                             payload_encrypted=cipher.encrypt(text.encode()).decode(), state="STAGED"))
        counts[table] = len(rows)
    batch.row_counts, batch.state = counts, "STAGED"
    await db.flush()
    return counts


# ─── Classifying ───────────────────────────────────────────────────────────
def payload(row: SourceRow) -> dict[str, str]:
    if not row.payload_encrypted:
        raise conflict("PAYLOAD_REMOVED", "The staged contents of this row were removed.", "ខ្លឹមសារនៃជួរនេះត្រូវបានលុបហើយ។")
    return json.loads(data_cipher().decrypt(row.payload_encrypted.encode()))


async def hold(db: AsyncSession, row: SourceRow, reason: str) -> None:
    row.state = "HELD"
    if not await db.scalar(select(func.count(MigrationException.id)).where(MigrationException.source_row_id == row.id, MigrationException.state == "DRAFT")):
        db.add(MigrationException(source_row_id=row.id, reason=reason, state="DRAFT"))


async def _parent(db: AsyncSession, row: SourceRow, data: dict[str, str]) -> Optional[SourceRow]:
    column, table = PARENTS[row.table_name]
    linked = (await db.execute(select(MigrationException.linked_row_id).where(MigrationException.source_row_id == row.id, MigrationException.linked_row_id.is_not(None)).order_by(MigrationException.created_at.desc()).limit(1))).scalar_one_or_none()
    stmt = select(SourceRow).where(SourceRow.table_name == table)       # the table is part of the key: customer 4 is not commune 4
    if linked:
        return (await db.execute(stmt.where(SourceRow.id == linked))).scalar_one_or_none()
    key = data.get(column, "")
    # The old file writes one province code as 21 and as 021. Another number of zeros counts only when a single row fits.
    keys = {key, *(key.lstrip("0").zfill(n) for n in range(1, 5))} if re.fullmatch(r"\d+", key, re.ASCII) else {key}
    found = {r.source_key: r for r in (await db.execute(stmt.where(SourceRow.batch_id == row.batch_id, SourceRow.source_key.in_(keys)))).scalars()}
    return found.get(key) or (next(iter(found.values())) if len(found) == 1 else None)


async def classify(db: AsyncSession, row: SourceRow) -> str:
    data = payload(row)
    kind = {"tbusers": "DISABLED_PROFILE", "tbcustomers": "APPLICANT", "tboperationyear": "PERIOD"}.get(row.table_name, "PLACE")
    problem = None
    if row.table_name == "tbletters":
        status = data.get("status")
        kind = "ZERO_STATUS" if status == "0" else f"STATUS_{status}"[:40] if status else "NO_STATUS"
        if not data.get("letterno"):
            problem = "The letter has no number"
    if "~" in row.source_key or row.source_key.startswith("row-"):
        problem = f"Key {TABLES[row.table_name][0]} is empty or appears twice in {row.table_name}"
    elif row.table_name in PARENTS and await _parent(db, row, data) is None:
        column, table = PARENTS[row.table_name]
        problem = f"{column} {data.get(column, '(empty)')} is not in {table}"
    row.classification, row.inferred_approval = kind, False
    if problem:
        await hold(db, row, problem)
    else:
        row.state = "CLASSIFIED"
    await db.flush()
    return kind


# ─── Loading ───────────────────────────────────────────────────────────────
class Held(Exception):
    """This row cannot be loaded; the text says why."""


INVISIBLE = "\u200b\u200c\u200d\ufeff\u00a0"
GENDERS = {"ស្រី": "FEMALE", "ប្រុស": "MALE", "female": "FEMALE", "male": "MALE", "f": "FEMALE", "m": "MALE"}


def _said(data: dict[str, str]) -> dict[str, str]:
    """What the old file really says: without invisible signs around a value, and without the dots typed into empty boxes."""
    clean = {k: v.strip(INVISIBLE + " \t\r\n") for k, v in data.items()}
    return {k: v for k, v in clean.items() if v.strip(".…-_ ")}


def _identity_number(text: Optional[str]) -> Optional[str]:
    """`No` is not a number: all people without a card would look like one person. The (01) after a number counts the cards."""
    number = re.sub(r"\s*\(\d{1,2}\)$", "", text or "")
    return number if re.search(r"\d", number) else None


def _day(text: Optional[str]) -> Optional[date]:
    text = re.sub(r"[ T]\d\d:\d\d(:\d\d)?$", "", (text or "").strip())
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %B %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    return None


async def _target_of(db: AsyncSession, row: SourceRow, data: dict[str, str]) -> uuid.UUID:
    parent = await _parent(db, row, data)
    found = await db.scalar(select(Crosswalk.target_id).where(Crosswalk.source_row_id == parent.id, Crosswalk.state == "BOUND")) if parent else None
    if not found:
        raise Held(f"The parent record in {PARENTS[row.table_name][1]} is not loaded")
    return uuid.UUID(found)


async def _village_of(db: AsyncSession, data: dict[str, str], prefix: str, batch_id: uuid.UUID) -> Optional[uuid.UUID]:
    """A village counts only when village and commune of the source agree with the register. Places of the same file go first."""
    village, commune = data.get(f"{prefix}village"), data.get(f"{prefix}commune")
    if not village or not commune:
        return None
    rows = (await db.execute(select(Village.id).join(Commune, Commune.id == Village.commune_id).where(
        (Village.village_code == village) | (Village.name_en == village) | (Village.name_kh == village), (Commune.commune_code == commune) | (Commune.name_en == commune) | (Commune.name_kh == commune)))).scalars().all()
    if len(rows) > 1:
        own = set((await db.execute(select(Crosswalk.target_id).join(SourceRow, SourceRow.id == Crosswalk.source_row_id).where(SourceRow.batch_id == batch_id, Crosswalk.target_id.in_([str(r) for r in rows])))).scalars())
        rows = [r for r in rows if str(r) in own]
    return rows[0] if len(rows) == 1 else None


async def _village_of_letter(db: AsyncSession, row: SourceRow, data: dict[str, str]) -> Optional[uuid.UUID]:
    """A letter names the commune by its key in the old file and the village by name or key."""
    key = data.get("communeen") or data.get("communekh")
    commune = await db.scalar(select(Crosswalk.target_id).join(SourceRow, SourceRow.id == Crosswalk.source_row_id).where(SourceRow.batch_id == row.batch_id, SourceRow.table_name == "tbcommunes", SourceRow.source_key == key, Crosswalk.state == "BOUND")) if key else None
    names = {data[n].casefold() for n in ("villageen", "villagekh") if data.get(n)}
    if not commune or not names:
        return None
    found = [v.id for v in (await db.execute(select(Village).where(Village.commune_id == uuid.UUID(commune)))).scalars() if names & {v.village_code, v.name_en.casefold(), v.name_kh.strip(INVISIBLE)}]
    return found[0] if len(found) == 1 else None


async def _place(db: AsyncSession, row: SourceRow, data: dict[str, str], model, code_field: str, stem: str, parent_field: Optional[str]) -> uuid.UUID:
    parent = await _target_of(db, row, data) if parent_field else None
    there = (await db.execute(select(model).where(getattr(model, code_field) == row.source_key))).scalar_one_or_none()
    if there:
        if parent_field and getattr(there, parent_field) != parent:
            raise Held(f"Code {row.source_key} exists under another parent")
        return there.id
    if not data.get(f"{stem}kh") and not data.get(stem):
        raise Held("The place has no name")
    place = model(**{code_field: row.source_key, "name_kh": data.get(f"{stem}kh") or data[stem], "name_en": data.get(stem) or data[f"{stem}kh"], "state": "DRAFT"}, **({parent_field: parent} if parent_field else {}))
    db.add(place)
    await db.flush()
    return place.id


async def _load(db: AsyncSession, tenant_id: uuid.UUID, row: SourceRow, data: dict[str, str]) -> uuid.UUID:
    table, source, data = row.table_name, data, _said(data)
    if table == "tbprovinces":
        return await _place(db, row, data, Province, "branch_code", "province", None)
    if table == "tbdistricts":
        return await _place(db, row, data, District, "district_code", "district", "province_id")
    if table == "tbcommunes":
        return await _place(db, row, data, Commune, "commune_code", "commune", "district_id")
    if table == "tbvillages":
        return await _place(db, row, data, Village, "village_code", "village", "commune_id")
    if table == "tboperationyear":
        label = data.get("operationyear", "")
        there = await db.scalar(select(OperationYear.id).where(OperationYear.year_value == label))
        if there:
            return there
        if not re.fullmatch(r"(19|20)\d\d", label):
            raise Held(f"{label or '(empty)'} is not a year")
        new: Any = OperationYear(year_value=label, opens_on=date(int(label), 1, 1), closes_on=date(int(label), 12, 31), state="LEGACY")
    elif table == "tbusers":
        login = (data.get("username") or "").lower()
        if not login.isascii() and data.get("usernameen"):       # the old program had names in Khmer here; nobody can sign in with this profile anyway
            login = ".".join(data["usernameen"].lower().split())
        if not re.fullmatch(r"[a-z0-9._-]{3,60}", login):
            raise Held("The login name is empty or has other characters than letters, digits, dot, hyphen")
        from app.core.database import AsyncSessionLocal

        async with AsyncSessionLocal() as every:
            taken = await every.scalar(select(func.count(User.id)).where(User.username == login))
        if taken:
            raise Held(f"The login name {login} is used already")
        new = User(username=login, full_name_en=" ".join(filter(None, [data.get("firstname"), data.get("lastname")]))[:120] or data.get("usernameen", login)[:120],
                   full_name_km=data["username"][:120] if data.get("username") and not data["username"].isascii() else None, gender=data.get("gender"),
                   division=(data.get("division") or "")[:120], position=(data.get("position") or "")[:120], phone=(data.get("phonenumber") or "")[:30] or None, state="PENDING", is_active=False)
    elif table == "tbcustomers":
        born, copied = _day(data.get("dob")), await db.scalar(select(Batch.captured_at).where(Batch.id == row.batch_id))
        if born and born.year >= copied.year:      # the old form proposed the day of the entry; nobody has typed a birth date there
            born = None
        gender = data.get("gender") or ""
        new = Customer(family_kh=data.get("lastnamekh"), given_kh=data.get("firstnamekh"), family_en=data.get("lastnameen"), given_en=data.get("firstnameen"), dob=born,
                       gender=GENDERS.get(gender.lower(), gender[:20]) or None, nationality=(data.get("nationality") or "")[:60] or None, phone=(data.get("phonenumber") or "")[:40] or None, state="LEGACY")
        db.add(new)
        await db.flush()
        await _suspect(db, new)
        number = _identity_number(data.get("nid"))
        if number:
            db.add(Identity(customer_id=new.id, nid_ciphertext=data_cipher().encrypt(number.encode()).decode(), nid_match_key=match_key(str(tenant_id), number), nid_hint=number_hint(number), state="LEGACY"))
        for prefix, kind in (("b", "BIRTH"), ("c", "CURRENT")):
            path = {level: data[prefix + level] for level in ("village", "commune", "district", "province") if data.get(prefix + level)}
            if path or (prefix == "c" and data.get("chomeno")):
                village = await _village_of(db, data, prefix, row.batch_id)
                db.add(Address(customer_id=new.id, village_id=village, address_kind=kind, house_no=data.get("chomeno") if prefix == "c" else None, street_no=data.get("cstreetno") if prefix == "c" else None,
                               group_no=data.get("cgroupno") if prefix == "c" else None, source_path=path, state="CONFIRMED" if village else "UNVERIFIED"))
    else:
        customer = await _target_of(db, row, data)
        year = await db.scalar(select(OperationYear.id).where(OperationYear.year_value == data.get("licenceyear", "")))
        if year is None:
            raise Held(f"Licence year {data.get('licenceyear', '(empty)')} is not in the periods")
        name = (data.get("companyname") or "(no name)")[:300]
        # The old database wrote the name into every letter; several letters of one person are still one company
        company = next((c for c in (await db.execute(select(Company).where(Company.customer_id == customer).order_by(Company.created_at, Company.id))).scalars() if _same(c.trading_name) == _same(name)), None)
        if company is None:
            company = Company(customer_id=customer, trading_name=name, state="LEGACY")
            db.add(company)
            await db.flush()
        store = Store(company_id=company.id, village_id=await _village_of_letter(db, row, data), store_no_en=(data.get("storenoen") or "")[:60] or None, store_no_kh=(data.get("storenokh") or "")[:60] or None,
                      local_numbers={tag: data[name][:60] for tag, name in (("en", "storenoen"), ("km", "storenokh")) if data.get(name)}, state="LEGACY")
        db.add(store)
        await db.flush()
        issued = _day(data.get("dateen"))
        new = Letter(customer_id=customer, store_id=store.id, operation_year_id=year, letter_no=data["letterno"][:60], date_en=f"{issued.day} {issued:%B %Y}" if issued else (data.get("dateen") or "")[:100] or None, date_kh=(data.get("datekh") or "")[:200] or None,
                     civil_date=issued, source_status=(data.get("status") or "")[:20] or None, description_en=data.get("descriptionen"), description_kh=data.get("descriptionkh"), state="IMPORTED")
        db.add(new)
        await db.flush()
        sealed = {k: v for k, v in source.items() if k not in ("lid", "cid")}
        db.add(LetterSnapshot(letter_id=new.id, payload_json=sealed, digest=hashlib.sha256(json.dumps(sealed, sort_keys=True, ensure_ascii=False).encode()).hexdigest(), state="LEGACY"))
        await db.flush()
        return new.id
    db.add(new)
    await db.flush()
    return new.id


def _same(name: Optional[str]) -> str:
    """A name without spaces and invisible signs, for comparing."""
    return re.sub(rf"[\s{INVISIBLE}]", "", name or "").casefold()


async def _suspect(db: AsyncSession, new: Customer) -> None:
    """The same Khmer name twice may be one person who was typed again. Nothing is joined: a person decides (FR-029)."""
    name = _same(f"{new.family_kh or ''}{new.given_kh or ''}")
    if not name:
        return
    known = (await db.execute(select(Customer).where(Customer.id != new.id, Customer.linked_to_id.is_(None), Customer.erased_at.is_(None), Customer.family_kh.is_not(None)).order_by(Customer.created_at, Customer.id))).scalars()
    first = next((c for c in known if _same(f"{c.family_kh or ''}{c.given_kh or ''}") == name), None)
    if first:
        db.add(DuplicateCase(customer_id=first.id, other_ref=new.id, reason="The old database has this Khmer name more than once", state="DRAFT"))


async def load_row(db: AsyncSession, tenant_id: uuid.UUID, row: SourceRow, walk: Optional[Crosswalk] = None) -> Optional[Crosswalk]:
    """BR-MIG-03: one crosswalk per source row. None when the row had to be held."""
    if row.state != "CLASSIFIED":
        raise conflict("INVALID_STATE", f"Classify the source row first, it is {row.state}.", "សូមចាត់ថ្នាក់ជួរប្រភពជាមុនសិន។", {"state": row.state})
    try:
        target = await _load(db, tenant_id, row, payload(row))
    except Held as why:
        await hold(db, row, str(why))
        await db.flush()
        return None
    walk = walk or (await db.execute(select(Crosswalk).where(Crosswalk.source_row_id == row.id))).scalar_one_or_none() or Crosswalk(source_row_id=row.id, target_table=TABLES[row.table_name][1])
    walk.target_id, walk.target_table, walk.state, row.state = str(target), TABLES[row.table_name][1], "BOUND", "LOADED"
    db.add(walk)
    await db.flush()
    return walk


async def load_batch(db: AsyncSession, tenant_id: uuid.UUID, batch: Batch) -> dict[str, int]:
    done, held = 0, 0
    for table in TABLES:
        for row in (await db.execute(select(SourceRow).where(SourceRow.batch_id == batch.id, SourceRow.table_name == table, SourceRow.state == "CLASSIFIED").order_by(SourceRow.source_key))).scalars().all():
            if await load_row(db, tenant_id, row):
                done += 1
            else:
                held += 1
        if batch.row_counts.get(table) is not None and not await db.scalar(select(func.count(Reconciliation.id)).where(Reconciliation.batch_id == batch.id, Reconciliation.table_name == table)):
            db.add(Reconciliation(batch_id=batch.id, table_name=table, state="DRAFT"))
    await _raise_series(db)
    await db.flush()
    for rec in (await db.execute(select(Reconciliation).where(Reconciliation.batch_id == batch.id, Reconciliation.state == "DRAFT"))).scalars():
        await count(db, rec, batch)
    return {"loaded": done, "held": held}


async def _raise_series(db: AsyncSession) -> None:
    """An open series goes on after the highest imported number, so that no number of the old register is given out twice."""
    from app.resources.letters import _highest_used

    for series in (await db.execute(select(NumberSeries).where(NumberSeries.state == "OPEN").with_for_update())).scalars().all():
        year = await db.get(OperationYear, series.operation_year_id)
        series.last_value = max(series.last_value, await _highest_used(SimpleNamespace(db=db), year, series.prefix))


async def count(db: AsyncSession, rec: Reconciliation, batch: Batch) -> None:
    states = dict((await db.execute(select(SourceRow.state, func.count(SourceRow.id)).where(SourceRow.batch_id == batch.id, SourceRow.table_name == rec.table_name).group_by(SourceRow.state))).all())
    rec.staged_count, rec.loaded_count, rec.held_count = int(batch.row_counts.get(rec.table_name, 0)), states.get("LOADED", 0), states.get("HELD", 0)

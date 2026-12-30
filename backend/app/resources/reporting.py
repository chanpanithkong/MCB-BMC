"""M10 Monthly reporting: periods, district totals, monthly rows, frozen reports and exports (FR-091 to FR-100).

A letter belongs to the month of its local issue date and to the district that was sealed with it, whatever happens to the store later.
A letter that replaces a misprint is no second case: it is listed, but not counted. A void does not take the letter out of its month; it is
listed in the month in which it took effect.
"""
import asyncio
import re
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Optional

from sqlalchemy import and_, func, or_, select

from app.core.deps import check_assurance
from app.core.exceptions import AppException, conflict, unprocessable
from app.models.base import as_utc, utc_now
from app.models.geography import Commune, District, Village
from app.models.licensing import Application, Letter, LetterSnapshot, Replacement, Void
from app.models.migration import Crosswalk, SourceRow
from app.models.reporting import DistrictTotal, Export, MonthlyRow, Period, ReportRun
from app.resources.applicants import short
from app.resources.intake import KINDS, seal
from app.resources.letters import of_letter
from app.services import documents
from app.services.common import in_parts
from app.services.engine import Action, Ctx, F, Resource, register
from app.services.old_places import places_of
from app.services.policy import month_bounds, policy_at
from app.services.print_files import discard, keep

EXPORT_MINUTES = 15
COUNTED = ("NEW", "RENEWAL")


@dataclass
class Case:
    letter: Letter
    kind: str                              # NEW, RENEWAL, REPLACEMENT, IMPORTED
    district: Optional[District]
    ordinal: int = 0


def next_month(first: date) -> date:
    return date(first.year + first.month // 12, first.month % 12 + 1, 1)


def of_district(column):
    return lambda villages: column.in_(select(Commune.district_id).join(Village, Village.commune_id == Commune.id).where(Village.id.in_(villages)))


def _whole(ctx: Ctx) -> None:
    if ctx.me.region("rpt", "M") is not None:
        raise AppException(403, "OUTSIDE_DISTRICT", "This covers the whole authority, but your grant covers one district.", "វាគ្របដណ្តប់អាជ្ញាធរទាំងមូល ប៉ុន្តែសិទ្ធិរបស់អ្នកគ្របដណ្តប់តែស្រុកមួយ។")


# ─── The letters of a month ────────────────────────────────────────────────
async def cases_of(ctx: Ctx, period: Period) -> list[Case]:
    """BR-RPT-01 and 02, ranked by the source letter number from high to low (BR-RPT-03)."""
    start, end = month_bounds(period.starts_on.year, period.starts_on.month, ctx.me.zone)
    letters = (await ctx.db.execute(select(Letter).where(or_(
        and_(Letter.issued_at >= start, Letter.issued_at < end, Letter.state.in_(["ISSUED", "SUPERSEDED", "VOIDED"])),
        and_(Letter.issued_at.is_(None), Letter.civil_date >= period.starts_on, Letter.civil_date < period.ends_on, Letter.state.in_(["VERIFIED", "SUPERSEDED", "VOIDED"])))))).scalars().all()
    requests, sealed, source, old, replaced = {}, {}, {}, {}, set()
    for part in in_parts({x.id for x in letters}):
        requests |= dict((await ctx.db.execute(select(Letter.id, Application.request_kind).join(Application, Application.id == Letter.application_id).where(Letter.id.in_(part)))).tuples().all())
        for letter_id, payload in (await ctx.db.execute(select(LetterSnapshot.letter_id, LetterSnapshot.payload_json).where(LetterSnapshot.letter_id.in_(part), LetterSnapshot.state == "SEALED"))).all():
            path = ((payload or {}).get("premises") or {}).get("path") or []
            sealed[letter_id] = path[1].get("code") if len(path) > 1 else None
        source |= dict((await ctx.db.execute(select(Crosswalk.target_id, SourceRow.source_key).join(SourceRow, SourceRow.id == Crosswalk.source_row_id).where(Crosswalk.target_table == "letters", Crosswalk.target_id.in_([str(i) for i in part])))).tuples().all())
        old |= await places_of(ctx.db, part)
        replaced |= set((await ctx.db.execute(select(Replacement.successor_ref).where(Replacement.state == "LINKED", Replacement.successor_ref.in_(part)))).scalars())
    everywhere = (await ctx.db.execute(select(District).order_by(District.created_at.desc()))).scalars().all()
    districts, by_id = {d.district_code: d for d in everywhere}, {d.id: d for d in everywhere}
    where = {x.id: by_id.get(old[x.id].district_id) if x.id in old else districts.get(sealed.get(x.id)) for x in letters}

    def rank(c: Case):
        digits = re.findall(r"\d+", source.get(str(c.letter.id)) or c.letter.letter_no or "")
        return int(digits[-1]) if digits else 0, as_utc(c.letter.issued_at).isoformat() if c.letter.issued_at else str(c.letter.civil_date), str(c.letter.id)

    found = [Case(x, "REPLACEMENT" if x.id in replaced else requests.get(x.id) or "IMPORTED", where[x.id]) for x in letters]
    found.sort(key=rank, reverse=True)
    for at, case in enumerate(found, 1):
        case.ordinal = at
    return found


def counts(cases: list[Case]) -> dict[str, int]:
    kinds = Counter(c.kind for c in cases)
    return {"new": kinds["NEW"], "renewal": kinds["RENEWAL"], "total": kinds["NEW"] + kinds["RENEWAL"], "replacements": kinds["REPLACEMENT"], "imported": kinds["IMPORTED"]}


def by_district(cases: list[Case]) -> list[dict[str, Any]]:
    groups: dict[Optional[uuid.UUID], list[Case]] = {}
    for c in cases:
        groups.setdefault(c.district.id if c.district else None, []).append(c)
    rows = []
    for group in groups.values():
        d, n = group[0].district, counts(group)
        if n["total"]:
            rows.append({"code": d.district_code if d else "", "name_kh": d.name_kh if d else "", "name_en": d.name_en if d else "", "new": n["new"], "renewal": n["renewal"], "total": n["total"]})
    return sorted(rows, key=lambda r: (not r["code"], r["code"]))


async def _voids(ctx: Ctx, period: Period) -> list[tuple[Void, Letter]]:
    start, end = month_bounds(period.starts_on.year, period.starts_on.month, ctx.me.zone)
    return list((await ctx.db.execute(select(Void, Letter).join(Letter, Letter.id == Void.letter_id).where(Void.state == "CONFIRMED", Void.decided_at >= start, Void.decided_at < end).order_by(Void.decided_at))).tuples().all())


async def _fill(ctx: Ctx, period: Period) -> dict[str, Any]:
    """One row for each letter and one total for each district. Safe to repeat while the month is open."""
    cases = await cases_of(ctx, period)
    rows = {r.letter_id: r for r in (await ctx.db.execute(select(MonthlyRow).where(MonthlyRow.period_id == period.id))).scalars()}
    for c in cases:
        row = rows.pop(c.letter.id, None) or MonthlyRow(period_id=period.id, letter_id=c.letter.id)
        row.ordinal, row.kind, row.state = c.ordinal, c.kind, "RANKED"
        ctx.db.add(row)
    totals = {t.district_id: t for t in (await ctx.db.execute(select(DistrictTotal).where(DistrictTotal.period_id == period.id))).scalars()}
    for key in {c.district.id if c.district else None for c in cases if c.kind in COUNTED} | set(totals):
        group = [c for c in cases if (c.district.id if c.district else None) == key]
        await _total(ctx, totals.get(key) or DistrictTotal(period_id=period.id, district_id=key), group)
    await ctx.db.flush()
    return {**counts(cases), "voids": len(await _voids(ctx, period)), "zone": ctx.me.zone.key,
            "unverified_left_out": await ctx.db.scalar(select(func.count(Letter.id)).where(Letter.state == "IMPORTED", Letter.civil_date >= period.starts_on, Letter.civil_date < period.ends_on))}


async def _total(ctx: Ctx, row: DistrictTotal, group: list[Case]) -> dict[str, int]:
    n, district = counts(group), await ctx.db.get(District, row.district_id) if row.district_id else None
    row.new_count, row.renewal_count, row.territory_id, row.state = n["new"], n["renewal"], district.territory_id if district else None, "CALCULATED"
    ctx.db.add(row)
    return n


# ─── Periods ───────────────────────────────────────────────────────────────
async def _period_create(ctx: Ctx, data: dict) -> None:
    if data["starts_on"].day != 1:
        raise unprocessable("ERR_VALIDATION_FAILED", "A period starts on the first day of a month", "រយៈពេលត្រូវចាប់ផ្តើមនៅថ្ងៃទីមួយនៃខែ", [{"field": "starts_on"}])
    data["ends_on"], data["summary"] = next_month(data["starts_on"]), {}


async def _open_period(ctx: Ctx, period_id: Any) -> Period:
    period = (await ctx.db.execute(select(Period).where(Period.id == period_id).with_for_update().execution_options(populate_existing=True))).scalar_one()
    if period.state == "CLOSED":
        raise conflict("PERIOD_CLOSED", "This month is closed. Its numbers stay as they are.", "ខែនេះបានបិទហើយ។ តួលេខនៅដដែល។", {"starts_on": str(period.starts_on)})
    return period


async def _prepare(ctx: Ctx, row: Period, p: dict) -> dict:
    _whole(ctx)
    row.summary = await _fill(ctx, row)
    return row.summary


async def _close(ctx: Ctx, row: Period, p: dict) -> dict:
    """NFR-52: after the last day, every letter of the month has one row here and in no other month."""
    _whole(ctx)
    if ctx.today() < row.ends_on:
        raise conflict("PERIOD_NOT_OVER", f"This month can be closed from {row.ends_on} on.", f"អាចបិទខែនេះបានចាប់ពីថ្ងៃទី {row.ends_on}។", {"ends_on": str(row.ends_on)})
    summary = await _fill(ctx, row)
    twice = await ctx.db.scalar(select(func.count(MonthlyRow.id)).where(MonthlyRow.period_id != row.id, MonthlyRow.letter_id.in_(select(MonthlyRow.letter_id).where(MonthlyRow.period_id == row.id))))
    if twice:
        raise conflict("IN_TWO_PERIODS", f"{twice} letters stand in another month too. Was the time zone of the office changed?", f"លិខិតចំនួន {twice} មាននៅក្នុងខែផ្សេងទៀតដែរ។ តើល្វែងម៉ោងបានផ្លាស់ប្តូរឬ?")
    row.summary, row.state = summary, "CLOSED"
    return summary


async def _period_extra(ctx: Ctx, row: Period) -> dict:
    if not row.summary or ctx.me.region("rpt", "V") is not None:
        return {}
    return {"summary": {k: row.summary[k] for k in ("new", "renewal", "total", "replacements", "imported", "voids", "unverified_left_out", "zone") if k in row.summary}}


def month_name(period: Period) -> str:
    return f"{period.starts_on:%Y-%m}"


register(Resource(
    path="periods", module="rpt", model=Period, title="Periods", ui="UI-RPT-01", api=1, purpose="Use local month boundaries with an exclusive upper limit.",
    label=month_name, search=["starts_on"], patch=False, states=["DRAFT", "CLOSED"], duplicate="DUPLICATE_PERIOD", order="-starts_on",
    fields=[F("starts_on", "From", "day", help="The first day of the month"), F("ends_on", "Until (not included)", "day", write=False)],
    before_create=_period_create, extra=_period_extra,
    actions=[Action("prepare", "Fill in now", _prepare, states=["DRAFT"], help="Makes the rows and district totals of the letters issued so far. The month stays open."),
             Action("close", "Close the month", _close, states=["DRAFT"], api="API-RPT-005", help="After the last day. Counts all letters once more; then the numbers stay as they are.")]))


# ─── District totals ───────────────────────────────────────────────────────
async def _total_create(ctx: Ctx, data: dict) -> None:
    await _open_period(ctx, data["period_id"])
    same = DistrictTotal.district_id == data["district_id"] if data.get("district_id") else DistrictTotal.district_id.is_(None)
    if await ctx.db.scalar(select(func.count(DistrictTotal.id)).where(DistrictTotal.period_id == data["period_id"], same)):
        raise conflict("DUPLICATE_DISTRICT_TOTAL", "This month has a total for the district already.", "ខែនេះមានចំនួនសរុបសម្រាប់ស្រុកនេះរួចហើយ។")


async def _calculate(ctx: Ctx, row: DistrictTotal, p: dict) -> dict:
    period = await _open_period(ctx, row.period_id)
    return await _total(ctx, row, [c for c in await cases_of(ctx, period) if (c.district.id if c.district else None) == row.district_id])


async def _total_extra(ctx: Ctx, row: DistrictTotal) -> dict:
    return {"total": row.new_count + row.renewal_count}


PERIOD, DISTRICT = F("period_id", "Period", ref="periods", edit=False), F("district_id", "District", ref="districts", required=False, edit=False, help="As sealed in the letters. Empty: letters without a known district")
register(Resource(
    path="district-totals", module="rpt", model=DistrictTotal, title="District totals", ui="UI-RPT-02", api=6, purpose="Group by the district captured at issue time.",
    label=lambda r: f"{r.new_count} + {r.renewal_count}", search=["state"], patch=False, states=["DRAFT", "CALCULATED"], duplicate="DUPLICATE_DISTRICT_TOTAL", place=of_district(DistrictTotal.district_id),
    find=lambda like: DistrictTotal.district_id.in_(select(District.id).where(or_(District.district_code.ilike(like, escape="\\"), District.name_kh.ilike(like, escape="\\"), District.name_en.ilike(like, escape="\\")))),
    fields=[PERIOD, DISTRICT, F("new_count", "New", "int", write=False), F("renewal_count", "Renewals", "int", write=False), F("territory_id", "Territory", ref="territories", required=False, write=False, listed=False)],
    before_create=_total_create, extra=_total_extra,
    actions=[Action("calculate", "Calculate", _calculate, api="API-RPT-010", help="Counts the new letters and renewals of the month in this district.")]))


# ─── Monthly rows ──────────────────────────────────────────────────────────
async def _row_create(ctx: Ctx, data: dict) -> None:
    period = await _open_period(ctx, data["period_id"])
    if data["letter_id"] not in {c.letter.id for c in await cases_of(ctx, period)}:
        raise unprocessable("OUTSIDE_PERIOD", "This letter was not issued in the month, or it is an import that nobody has verified", "លិខិតនេះមិនបានចេញក្នុងខែនេះទេ ឬជាលិខិតនាំចូលដែលមិនទាន់ផ្ទៀងផ្ទាត់", [{"field": "letter_id"}])


async def _rank(ctx: Ctx, row: MonthlyRow, p: dict) -> dict:
    _whole(ctx)
    await _fill(ctx, await _open_period(ctx, row.period_id))
    return {"ordinal": row.ordinal, "rows": await ctx.db.scalar(select(func.count(MonthlyRow.id)).where(MonthlyRow.period_id == row.period_id))}


register(Resource(
    path="monthly-rows", module="rpt", model=MonthlyRow, title="Monthly rows", ui="UI-RPT-03", api=11, purpose="Assign stable descending sequence by source letter id for legacy comparisons.",
    label=lambda r: f"{r.ordinal} · {short(r.letter_id)}", search=["kind"], patch=False, states=["DRAFT", "RANKED"], duplicate="DUPLICATE_MONTHLY_ROW", order="ordinal", place=of_letter(MonthlyRow.letter_id),
    find=lambda like: MonthlyRow.letter_id.in_(select(Letter.id).where(Letter.letter_no.ilike(like, escape="\\"))),
    fields=[PERIOD, F("letter_id", "Letter", ref="letters", edit=False), F("ordinal", "Number in the list", "int", write=False), F("kind", "Kind", options=[*COUNTED, "REPLACEMENT", "IMPORTED"], required=False, write=False)],
    before_create=_row_create,
    actions=[Action("rank", "Number the rows", _rank, api="API-RPT-015", help="Numbers all letters of the month from the highest letter number down, as the old report did.")]))


async def legacy_comparison(ctx: Ctx) -> dict[str, Any]:
    """The view of the old report (SRS 20, Appendix K): status 0, inner joins to the applicant and to the places that stand in the letter, highest number first, and no month. Kept apart from the totals."""
    letters = (await ctx.db.execute(select(Letter).where(Letter.source_status == "0"))).scalars().all()
    old = await places_of(ctx.db, [x.id for x in letters])
    rows = sorted(({"letter_no": x.letter_no, "issued_on": str(x.civil_date) if x.civil_date else None, "in_old_report": bool(x.customer_id and x.id in old and old[x.id].joined), "state": x.state} for x in letters), key=lambda r: (-int((re.findall(r"\d+", r["letter_no"]) or ["0"])[-1]), r["letter_no"]))
    joined = sum(r["in_old_report"] for r in rows)
    return {"letters_with_status_0": len(rows), "in_the_old_report": joined, "left_out_by_the_joins": len(rows) - joined, "rows": rows}


# ─── Report runs ───────────────────────────────────────────────────────────
async def _filters(ctx: Ctx, data: dict, before: Optional[ReportRun] = None) -> None:
    def value(name: str) -> Any:
        return data.get(name, getattr(before, name) if before else None)
    period, district = await ctx.get(Period, value("period_id"), "period_id"), await ctx.db.get(District, value("district_id")) if value("district_id") else None
    data["filter_json"] = {"month": month_name(period), "district": district.district_code if district else None, "request_kind": value("request_kind")}
    data["zone_id"], data["as_of"] = ctx.me.zone.key, utc_now()


async def _run_update(ctx: Ctx, row: ReportRun, data: dict) -> None:
    await _filters(ctx, data, row)


async def _freeze(ctx: Ctx, row: ReportRun, p: dict) -> dict:
    """FR-097: filters, zone, policy and moment are kept with the numbers, so a later issue changes nothing here."""
    period, now = await ctx.get(Period, row.period_id, "period_id"), utc_now()
    cases = [c for c in await cases_of(ctx, period) if (row.district_id is None or (c.district and c.district.id == row.district_id)) and (row.request_kind is None or c.kind == row.request_kind)]
    chosen = {c.letter.id for c in cases}
    if row.district_id is None and row.request_kind is None:
        voids = await _voids(ctx, period)
    else:       # a void belongs to the district and request of its letter, which may be of an earlier month
        voids = [(v, x) for v, x in await _voids(ctx, period) if x.id in chosen or await _fits(ctx, x, row)]
    row.result = {"totals": counts(cases), "districts": by_district(cases),
                  "letters": [{"ordinal": c.ordinal, "letter_no": c.letter.letter_no, "issued_on": str(c.letter.civil_date), "kind": c.kind, "district": c.district.district_code if c.district else "", "name_kh": c.district.name_kh if c.district else "", "name_en": c.district.name_en if c.district else ""} for c in cases],
                  "voids": [{"letter_no": x.letter_no, "issued_on": str(x.civil_date), "void_from": str(as_utc(v.decided_at).astimezone(ctx.me.zone).date())} for v, x in voids]}
    policy = await policy_at(ctx.db, row.jurisdiction_id, "MONEY_CHANGER", now) if row.jurisdiction_id else None
    row.as_of, row.zone_id, row.policy_ref, row.digest, row.state = now, ctx.me.zone.key, policy.id if policy else None, seal(row.result), "FROZEN"
    return {"totals": row.result["totals"], "as_of": now.isoformat(), "digest": row.digest}


async def _fits(ctx: Ctx, letter: Letter, row: ReportRun) -> bool:
    first = letter.civil_date.replace(day=1)
    return any(c.letter.id == letter.id and (row.district_id is None or (c.district and c.district.id == row.district_id)) and (row.request_kind is None or c.kind == row.request_kind)
               for c in await cases_of(ctx, Period(starts_on=first, ends_on=next_month(first))))


async def _run_extra(ctx: Ctx, row: ReportRun) -> dict:
    if not row.result:
        return {"filter": row.filter_json}
    return {"filter": row.filter_json, "unchanged_since_freeze": seal(row.result) == row.digest, **{k: row.result[k][:200] if k == "letters" else row.result[k] for k in ("totals", "districts", "voids", "letters")}}


register(Resource(
    path="report-runs", module="rpt", model=ReportRun, title="Report runs", ui="UI-RPT-04", api=16, purpose="Record filters and cutoff before producing district summaries.",
    label=lambda r: " · ".join(filter(None, [(r.filter_json or {}).get("month"), (r.filter_json or {}).get("district"), (r.filter_json or {}).get("request_kind"), short(r.id)])), search=["zone_id", "digest"], states=["DRAFT", "FROZEN"], order="-as_of",
    place=of_district(ReportRun.district_id),
    fields=[F("period_id", "Period", ref="periods"), F("district_id", "District", ref="districts", required=False, help="Empty: all districts"), F("request_kind", "Request", options=KINDS, max=20, required=False, help="Empty: new letters and renewals"),
            F("jurisdiction_id", "Jurisdiction", ref="jurisdictions", required=False, listed=False, help="Notes the policy that was in force"), F("as_of", "As of", "time", write=False), F("zone_id", "Time zone", write=False, listed=False), F("digest", "Digest (SHA-256)", required=False, write=False, listed=False)],
    before_create=_filters, before_update=_run_update, extra=_run_extra,
    actions=[Action("freeze", "Freeze", _freeze, states=["DRAFT"], api="API-RPT-020", help="Counts now and keeps the result. Letters that are issued later do not change this report.")]))


# ─── Exports ───────────────────────────────────────────────────────────────
TABLES: dict[str, tuple[str, list[str], str, list[str]]] = {
    "DISTRICT_TOTALS": ("Letters by district", ["District code", "Name (Khmer)", "Name (English)", "New", "Renewals", "Total"], "districts", ["code", "name_kh", "name_en", "new", "renewal", "total"]),
    "LETTER_REGISTER": ("Letters of the month", ["No.", "Letter no.", "Issued on", "Kind", "District code", "Name (Khmer)", "Name (English)"], "letters", ["ordinal", "letter_no", "issued_on", "kind", "district", "name_kh", "name_en"]),
    "VOIDS": ("Voided letters", ["Letter no.", "Issued on", "Void from"], "voids", ["letter_no", "issued_on", "void_from"]),
}


async def _export_create(ctx: Ctx, data: dict) -> None:
    """SEC-38: the right to export and the second factor are checked now; the right is checked again when the file is fetched."""
    check_assurance(ctx.me)
    run = await ctx.get(ReportRun, data["report_run_id"], "report_run_id")
    if run.state != "FROZEN" or seal(run.result) != run.digest:
        raise conflict("REPORT_NOT_FROZEN", "Freeze the report first.", "សូមបង្កករបាយការណ៍ជាមុនសិន។", {"state": run.state})
    data["valid_until"] = utc_now() + timedelta(minutes=EXPORT_MINUTES)


async def _export_file(ctx: Ctx, row: Export) -> None:
    run = await ctx.get(ReportRun, row.report_run_id, "report_run_id")
    title, columns, part, names = TABLES[row.content]
    rows = [[item[n] for n in names] for item in run.result[part]]
    if row.content == "DISTRICT_TOTALS":
        rows = [r if r[0] else ["", "មិនស្គាល់ស្រុក", "District not known", *r[3:]] for r in rows]
        rows.append(["", "សរុប", "Total", *(run.result["totals"][n] for n in ("new", "renewal", "total"))])
    chosen = " · ".join(str(v) for v in run.filter_json.values() if v)
    now = utc_now()
    if row.file_format == "csv":
        data = await asyncio.to_thread(documents.csv_file, columns, rows)
    elif row.file_format == "xlsx":
        data = await asyncio.to_thread(documents.workbook, title, columns, rows)
    else:
        data = await asyncio.to_thread(documents.table_pdf, title, f"{chosen}. As of {as_utc(run.as_of).astimezone(ctx.me.zone):%Y-%m-%d %H:%M} {run.zone_id} · {run.digest[:12]}", f"{ctx.tenant.office_code} · {ctx.tenant.office_name}", columns, rows, now, f"{now.astimezone(ctx.me.zone):%Y-%m-%d %H:%M} · {ctx.me.username}")
    await keep(row, ctx.tenant.id, data, row.file_format, documents.file_type(row.file_format))
    await ctx.db.flush()


def usable(row: Export, now: datetime) -> bool:
    return row.state == "READY" and now < as_utc(row.valid_until)


async def _expire(ctx: Ctx, row: Export, p: dict) -> dict:
    await discard(row)
    row.state, row.removed_at = "EXPIRED", utc_now()
    return {"removed": True}


async def expire_exports(db, now: datetime) -> int:
    """Housekeeping: files whose time is over. The frozen report stays (FR-099)."""
    old = (await db.execute(select(Export).where(Export.state == "READY", Export.valid_until <= now).limit(200))).scalars().all()
    for row in old:
        await discard(row)
        row.state, row.removed_at = "EXPIRED", now
    return len(old)


register(Resource(
    path="exports", module="rpt", model=Export, title="Exports", ui="UI-RPT-05", api=21, purpose="Expire the download grant independently of the report.",
    label=lambda r: f"{r.content} · {r.file_format} · {short(r.id)}", search=["purpose", "digest"], patch=False, states=["READY", "EXPIRED"], initial_state="READY", place=lambda villages: Export.report_run_id.in_(select(ReportRun.id).where(of_district(ReportRun.district_id)(villages))),
    fields=[F("report_run_id", "Report", ref="report-runs"), F("content", "Contents", options=list(TABLES), default="DISTRICT_TOTALS", max=30), F("file_format", "File", options=["xlsx", "pdf", "csv"], default="xlsx", max=10), F("purpose", "Purpose", max=300, help="Who gets the file, and what for"),
            F("valid_until", "Works until", "time", write=False), F("removed_at", "Removed", "time", required=False, write=False, listed=False), F("digest", "Digest (SHA-256)", required=False, write=False, listed=False)],
    before_create=_export_create, after_create=_export_file,
    actions=[Action("expire", "End now", _expire, states=["READY"], api="API-RPT-025", help="Deletes the file before its 15 minutes are over. The report stays.")]))

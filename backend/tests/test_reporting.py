"""M10 Monthly reporting (TS-046 to TS-050)."""
import io
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app.core.rbac import DEFAULT_RBAC_MATRIX
from app.models.base import utc_now
from app.models.geography import District
from app.models.licensing import Application, Customer, Letter, LetterSnapshot, OperationYear, Replacement, Store, Void
from app.models.migration import Batch, Crosswalk, SourceRow
from app.models.reporting import Export, MonthlyRow, Period
from app.resources.intake import seal
from app.resources.reporting import expire_exports, next_month
from tests.conftest import unique
from tests.test_access import new_person

pytestmark = pytest.mark.asyncio
_months = iter([date(2020 + n // 12, n % 12 + 1, 1) for n in range(0, 60, 2)])       # every second month, so the month after is free


async def written(db, at, number=None, kind="NEW", district="0102", state="ISSUED", **more):
    """A letter as the issue leaves it: with the district in its seal. Each has its own application."""
    customer, store, year = [await db.scalar(select(m.id).limit(1)) for m in (Customer, Store, OperationYear)]
    case = Application(customer_id=customer, store_id=store, operation_year_id=year, request_kind=kind, state="ISSUED") if kind else None
    if case:
        db.add(case)
        await db.flush()
    row = Letter(letter_no=number or unique("R"), customer_id=customer, store_id=store, operation_year_id=year, application_id=case.id if case else None, issued_at=at, civil_date=(at + timedelta(hours=7)).date(), state=state, **more)
    db.add(row)
    await db.flush()
    content = {"letter_no": row.letter_no, "premises": {"path": [{"code": district[:2]}, {"code": district}]} if district else {}}
    db.add(LetterSnapshot(letter_id=row.id, payload_json=content, digest=seal(content), state="SEALED"))
    await db.commit()
    return row


def noon(first, day=10):
    return datetime(first.year, first.month, day, 5, tzinfo=timezone.utc)


async def rows_of(who, period):
    return await who.get(f"/monthly-rows?period_id={period['id']}&page_size=100&sort=ordinal")


async def test_ac091_the_last_second_of_the_local_year(people, own_db):
    analyst = await people("analyst")
    year = utc_now().year + 3        # AC-091 names 2026; a later year has no sample letters and is never over
    last = await written(own_db, datetime(year, 12, 31, 16, 59, 59, tzinfo=timezone.utc))
    first = await written(own_db, datetime(year, 12, 31, 17, 0, 0, tzinfo=timezone.utc))
    december, january = [await analyst.create("periods", starts_on=d) for d in (f"{year}-12-01", f"{year + 1}-01-01")]
    assert december["ends_on"] == f"{year + 1}-01-01" == january["starts_on"]
    for period, inside, outside in ((december, last, first), (january, first, last)):
        await analyst.act("periods", period, "prepare")
        there = {r["letter_id"] for r in await rows_of(analyst, period)}
        assert str(inside.id) in there and str(outside.id) not in there
    assert (await analyst.act("periods", january, "close", 409))["code"] == "PERIOD_NOT_OVER"
    assert (await analyst.create("periods", 422, starts_on=f"{year}-11-02"))["code"] == "ERR_VALIDATION_FAILED"
    assert (await analyst.create("periods", 409, starts_on=f"{year}-12-01"))["code"] == "DUPLICATE_PERIOD"


async def test_nfr52_twelve_closings_and_every_letter_in_exactly_one(people, own_db):
    analyst, letters, periods = await people("analyst"), [], []
    first = date(2015, 1, 1)
    for _ in range(12):
        start = datetime(first.year, first.month, 1, tzinfo=timezone.utc) - timedelta(hours=7)
        letters += [await written(own_db, start), await written(own_db, start - timedelta(seconds=1)) if first.month > 1 else await written(own_db, noon(first))]
        periods.append(await analyst.create("periods", starts_on=str(first)))
        first = next_month(first)
    for period in periods:
        assert (await analyst.act("periods", period, "close"))["state"] == "CLOSED"
    found = (await own_db.execute(select(MonthlyRow.letter_id).join(Period, Period.id == MonthlyRow.period_id).where(Period.starts_on >= date(2015, 1, 1), Period.starts_on < date(2016, 1, 1)))).scalars().all()
    assert len(found) == 24 and set(found) == {x.id for x in letters}


async def test_ac093_seven_new_and_three_renewals_are_ten_in_their_district(people, own_db):
    analyst, month = await people("analyst"), next(_months)
    for n in range(10):
        await written(own_db, noon(month, n + 1), kind="NEW" if n < 7 else "RENEWAL")
    elsewhere = await written(own_db, noon(month), district="0101")
    nowhere = await written(own_db, noon(month), district=None)
    misprint, void = await written(own_db, noon(month), district="0101", state="SUPERSEDED"), await written(own_db, noon(month), district="0101", state="VOIDED")
    better = await written(own_db, noon(month, 11), district="0101")
    own_db.add_all([Replacement(letter_id=misprint.id, successor_ref=better.id, reason="Misprint", state="LINKED"), Void(letter_id=void.id, reason="x", authorized_by="y", state="CONFIRMED", decided_at=noon(next_month(month)))])
    unverified = await written(own_db, noon(month), kind=None, state="IMPORTED")
    unverified.issued_at = None
    checked = await written(own_db, noon(month), kind=None, state="VERIFIED")
    checked.issued_at = None
    await own_db.commit()
    period = await analyst.create("periods", starts_on=str(month))
    districts = {d.district_code: str(d.id) for d in (await own_db.execute(select(District))).scalars()}
    one = await analyst.create("district-totals", period_id=period["id"], district_id=districts["0102"])
    done = await analyst.act("district-totals", one, "calculate")
    assert (done["new_count"], done["renewal_count"], done["extra"]["total"]) == (7, 3, 10)
    assert (await analyst.create("district-totals", 409, period_id=period["id"], district_id=districts["0102"]))["code"] == "DUPLICATE_DISTRICT_TOTAL"
    # The holder moves later: the total stays with the district of the seal (BR-RPT-02)
    summary = (await analyst.act("periods", period, "close"))["extra"]["summary"]
    assert {k: summary[k] for k in ("new", "renewal", "total", "replacements", "imported", "voids", "unverified_left_out")} == {"new": 11, "renewal": 3, "total": 14, "replacements": 1, "imported": 1, "voids": 0, "unverified_left_out": 1}
    totals = {t["district_id"]: (t["new_count"], t["renewal_count"]) for t in await analyst.get(f"/district-totals?period_id={period['id']}")}
    assert totals == {districts["0102"]: (7, 3), districts["0101"]: (3, 0), None: (1, 0)}
    assert elsewhere.id != nowhere.id and len(await rows_of(analyst, period)) == 16
    for path, fields in (("district-totals", {"district_id": districts["0101"]}), ("monthly-rows", {"letter_id": str(better.id)})):
        assert (await analyst.create(path, 409, period_id=period["id"], **fields))["code"] == "PERIOD_CLOSED"
    assert (await analyst.act("district-totals", one, "calculate", 409))["code"] == "PERIOD_CLOSED"
    following = await analyst.create("periods", starts_on=str(next_month(month)))
    assert (await analyst.act("periods", following, "prepare"))["outcome"]["voids"] == 1       # listed where it took effect


async def test_ac095_source_numbers_19_and_12_get_ranks_1_and_2(people, own_db):
    analyst, month = await people("analyst"), next(_months)
    batch = Batch(file_digest=unique("D"), captured_at=utc_now(), source_name="x", row_counts={}, state="LOADED")
    own_db.add(batch)
    await own_db.flush()
    made = {}
    for source, number in (("12", "900"), ("19", "800")):
        row = made[source] = await written(own_db, noon(month), number, kind=None, state="VERIFIED", source_status="0")
        row.issued_at = None
        old = SourceRow(batch_id=batch.id, table_name="tbletters", source_key=source, row_digest="x", classification="ZERO_STATUS", inferred_approval=False, state="LOADED")
        own_db.add(old)
        await own_db.flush()
        own_db.add(Crosswalk(source_row_id=old.id, target_table="letters", target_id=str(row.id), state="BOUND"))
    await own_db.commit()
    period = await analyst.create("periods", starts_on=str(month))
    outside = await written(own_db, noon(next_month(month)))
    assert (await analyst.create("monthly-rows", 422, period_id=period["id"], letter_id=str(outside.id)))["code"] == "OUTSIDE_PERIOD"
    low = await analyst.create("monthly-rows", period_id=period["id"], letter_id=str(made["12"].id))
    assert (await analyst.act("monthly-rows", low, "rank"))["outcome"] == {"ordinal": 2, "rows": 2}
    assert [(r["ordinal"], r["letter_id"]) for r in await rows_of(analyst, period)] == [(1, str(made["19"].id)), (2, str(made["12"].id))]
    old_view = await analyst.get("/monthly-rows/legacy-comparison")
    assert old_view["letters_with_status_0"] >= 2 and old_view["letters_with_status_0"] == old_view["in_the_old_report"] + old_view["left_out_by_the_joins"]
    assert [r["letter_no"] for r in old_view["rows"] if r["letter_no"] in ("900", "800")] == ["900", "800"]
    await (await people("intake")).get("/monthly-rows/legacy-comparison", 403)


async def test_ac097_ac099_a_frozen_report_and_a_file_for_fifteen_minutes(people, office, own_db, monkeypatch):
    from app.api.v1 import papers

    analyst, month = await people("analyst"), next(_months)
    await written(own_db, noon(month))
    renewed = await written(own_db, noon(month), kind="RENEWAL")
    own_db.add(Void(letter_id=renewed.id, reason="x", authorized_by="y", state="CONFIRMED", decided_at=noon(month, 20)))
    await own_db.commit()
    period = await analyst.create("periods", starts_on=str(month))
    run = await analyst.create("report-runs", period_id=period["id"], jurisdiction_id=office["id"])
    assert (await analyst.create("exports", 409, report_run_id=run["id"], purpose="Ministry"))["code"] == "REPORT_NOT_FROZEN"
    frozen = await analyst.act("report-runs", run, "freeze")
    assert frozen["extra"]["totals"]["total"] == 2 and frozen["extra"]["filter"]["month"] == f"{month:%Y-%m}" and frozen["zone_id"] == "Asia/Phnom_Penh"
    assert [v["letter_no"] for v in frozen["extra"]["voids"]] == [renewed.letter_no]
    only = await analyst.create("report-runs", period_id=period["id"], request_kind="NEW")
    only = await analyst.act("report-runs", await analyst.patch("report-runs", only, district_id=str(await own_db.scalar(select(District.id).where(District.district_code == "0102")))), "freeze")
    assert only["extra"]["totals"]["total"] == 1 and only["extra"]["voids"] == [] and only["extra"]["filter"] == {"month": f"{month:%Y-%m}", "district": "0102", "request_kind": "NEW"}
    await written(own_db, noon(month, 12))
    later = await analyst.get(f"/report-runs/{run['id']}")
    assert later["extra"]["totals"]["total"] == 2 and later["extra"]["unchanged_since_freeze"]
    assert (await analyst.act("report-runs", run, "freeze", 409))["code"] == "INVALID_STATE"

    export = await analyst.create("exports", report_run_id=run["id"], purpose="Monthly letter to the ministry")
    made, until = datetime.fromisoformat(export["created_at"]), datetime.fromisoformat(export["valid_until"])
    assert timedelta(minutes=14, seconds=55) < until - made <= timedelta(minutes=15, seconds=5)
    link = await analyst.post(f"/exports/{export['id']}/link")
    sheet = load_workbook(io.BytesIO((await analyst.get(f"/documents/file?grant={link['grant']}")).content)).active
    assert "Total" in [c.value for row in sheet.iter_rows() for c in row]
    for kind, content in (("pdf", "VOIDS"), ("csv", "LETTER_REGISTER")):
        other = await analyst.create("exports", report_run_id=run["id"], purpose="Archive", file_format=kind, content=content)
        file = await analyst.get(f"/documents/file?grant={(await analyst.post('/exports/' + other['id'] + '/link'))['grant']}")
        assert file.content.startswith(b"%PDF") if kind == "pdf" else renewed.letter_no in file.text
    monkeypatch.setattr(papers, "utc_now", lambda: until)            # exactly at minute 15
    assert (await analyst.post(f"/exports/{export['id']}/link", status=410))["code"] == "EXPORT_EXPIRED"
    assert (await analyst.get(f"/documents/file?grant={link['grant']}", 410))["code"] == "EXPORT_EXPIRED"
    monkeypatch.undo()
    assert await expire_exports(own_db, until) >= 1
    await own_db.commit()
    gone = await analyst.get(f"/exports/{export['id']}")
    assert gone["state"] == "EXPIRED" and gone["removed_at"] and (await analyst.get(f"/report-runs/{run['id']}"))["state"] == "FROZEN"
    last = await analyst.act("exports", await analyst.create("exports", report_run_id=run["id"], purpose="x"), "expire")
    assert last["state"] == "EXPIRED" and not (await own_db.execute(select(Export.object_key).where(Export.id == uuid.UUID(last["id"])))).scalar_one()


async def test_sec38_a_right_that_was_taken_away_stops_the_download(people, own_db, monkeypatch):
    analyst, auditor, month = await people("analyst"), await people("auditor"), next(_months)
    period = await analyst.create("periods", starts_on=str(month))
    run = await analyst.act("report-runs", await analyst.create("report-runs", period_id=period["id"]), "freeze")
    assert run["extra"]["totals"]["total"] == 0
    export = await analyst.create("exports", report_run_id=run["id"], purpose="x")
    grant = (await analyst.post(f"/exports/{export['id']}/link"))["grant"]
    await auditor.get(f"/report-runs/{run['id']}")
    await auditor.create("exports", 403, report_run_id=run["id"], purpose="x")
    await auditor.post(f"/exports/{export['id']}/link", status=403)
    administrator = await people("administrator")
    role = next(r for r in await administrator.get("/roles?page_size=100") if r["code"] == "ANALYST")
    await administrator.patch("roles", role, rights={**DEFAULT_RBAC_MATRIX["ANALYST"], "rpt": "V"})
    try:
        await analyst.get(f"/documents/file?grant={grant}", 403)
    finally:
        role = await administrator.get(f"/roles/{role['id']}")
        await administrator.patch("roles", role, rights=DEFAULT_RBAC_MATRIX["ANALYST"])
    assert (await analyst.get(f"/documents/file?grant={grant}")).content
    from app.core import config

    monkeypatch.setattr(config.get_settings(), "REQUIRE_MFA", True)      # exports ask for the second factor (FR-152)
    assert (await analyst.create("exports", 403, report_run_id=run["id"], purpose="x"))["code"] == "STEP_UP_REQUIRED"


async def test_an_analyst_of_one_district_sees_only_that_district(people, own_db):
    analyst, month = await people("analyst"), next(_months)
    await written(own_db, noon(month), district="0101")
    period = await analyst.create("periods", starts_on=str(month))
    await analyst.act("periods", period, "prepare")
    districts = {d.district_code: str(d.id) for d in (await own_db.execute(select(District))).scalars()}
    whole = await analyst.act("report-runs", await analyst.create("report-runs", period_id=period["id"]), "freeze")
    export = await analyst.create("exports", report_run_id=whole["id"], purpose="x")
    _, local = await new_person(people, "ANALYST")       # district 0102
    assert "summary" not in (await local.get(f"/periods/{period['id']}"))["extra"]
    for action in ("prepare", "close"):
        assert (await local.act("periods", period, action, 403))["code"] == "OUTSIDE_DISTRICT"
    assert await local.get(f"/district-totals?period_id={period['id']}") == []
    await local.get(f"/report-runs/{whole['id']}", 404)
    await local.post(f"/exports/{export['id']}/link", status=404)
    await local.get("/monthly-rows/legacy-comparison", 403)
    assert (await local.create("report-runs", 403, period_id=period["id"]))["code"] == "OUTSIDE_DISTRICT"
    own = await local.act("report-runs", await local.create("report-runs", period_id=period["id"], district_id=districts["0102"]), "freeze")
    assert own["extra"]["totals"]["total"] == 0 and own["extra"]["districts"] == []

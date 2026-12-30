"""M11 Access migration (AC-101 to AC-110), with synthetic rows in the shape of the real file."""
import json
import uuid

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.models.auth import User
from app.models.licensing import Application, Customer, Letter
from app.models.migration import Crosswalk, SourceRow
from tests.conftest import unique

pytestmark = pytest.mark.asyncio


def access_file(tag: str) -> bytes:
    """114 letters with status 0; two of them name a customer who is not there. Customer 4 and commune 4 share their key."""
    return json.dumps({
        "tbprovinces": [{"branchcode": f"0{tag}", "province": "Province", "provincekh": "ខេត្ត"}],
        "tbdistricts": [{"did": f"D{tag}", "district": "District", "districtkh": "ស្រុក", "branchcode": f"0{tag}"}],
        "tbcommunes": [{"cid": "4", "commune": f"Commune {tag}", "communekh": "ឃុំ", "did": f"D{tag}"}],
        "tbvillages": [{"vid": f"V{tag}", "village": "Village", "villagekh": "ភូមិ", "cid": "4"}],
        "tboperationyear": [{"id": 1, "operationyear": "2019"}],
        "tbusers": [{"uid": 1, "username": f"old{tag.lower()}", "password": "plain-secret", "firstname": "Old", "lastname": "User", "division": "Licensing", "position": "Clerk"}],
        "tbcustomers": [{"cid": n, "lastnameen": f"F{n}", "firstnameen": "G", "nid": f"01000{n}", "Ethnicity": "x-secret", "dob": "1990-06-15"} for n in range(1, 11)],
        "tbletters": [{"lid": n, "cid": 999 if n > 112 else n % 10 + 1, "letterno": n, "status": 0, "licenceyear": "2019", "companyname": f"Shop {n}", "storenoen": "007", "dateen": "2019-02-01"} for n in range(1, 115)],
    }, ensure_ascii=False).encode()


async def upload(lead, data, name="old.json", status=200):
    return await lead.call("POST", "/batches/upload", status, files={"file": (name, data)}, data={"captured_at": "2026-12-28T08:00:00+07:00"})


async def test_the_whole_way_of_one_file(people, own_db):
    lead = await people("migration")
    data = access_file(unique("")[:6])
    applications = await own_db.scalar(select(func.count(Application.id)))
    earlier = set((await own_db.execute(select(Letter.id))).scalars())
    customers = await own_db.scalar(select(func.count(Customer.id)))
    batch = await upload(lead, data)
    again = await upload(lead, data, "copy.json")
    assert again["id"] == batch["id"] and again["existing"] and not batch["existing"]                      # AC-101
    await lead.act("batches", batch, "stage")
    rows = (await own_db.execute(select(SourceRow).where(SourceRow.batch_id == uuid.UUID(batch["id"])))).scalars().all()
    assert len(rows) == 130 and not [r for r in rows if "Shop " in r.payload_encrypted or '"companyname"' in r.payload_encrypted]      # with a space and quotes: four letters alone turn up in random text
    done = (await lead.act("batches", batch, "classify-rows"))["outcome"]
    assert done["classes"]["ZERO_STATUS"] == 114 and done["inferred_approvals"] == 0 and done["held"] == 2  # AC-103
    held = await lead.get("/exceptions?q=999 is not in tbcustomers&page_size=100")
    assert len([h for h in held if h["state"] == "DRAFT"]) >= 2                                              # AC-107
    out = (await lead.act("batches", batch, "load"))["outcome"]
    assert out == {"loaded": 128, "held": 0}
    recs = {r["table_name"]: r for r in await lead.get(f"/reconciliations?batch_id={batch['id']}&page_size=20")}
    signed = await lead.act("reconciliations", recs["tbletters"], "signoff")
    assert (signed["staged_count"], signed["loaded_count"], signed["held_count"], signed["state"]) == (114, 112, 2, "SIGNED")  # AC-109
    # AC-105: customer 4 and commune 4 lead to two different records
    own_db.expunge_all()
    walks = {t: w for t, w in (await own_db.execute(select(SourceRow.table_name, Crosswalk).join(Crosswalk, Crosswalk.source_row_id == SourceRow.id).where(SourceRow.batch_id == rows[0].batch_id, SourceRow.source_key == "4"))).all()}
    assert walks["tbcustomers"].target_table == "customers" and walks["tbcommunes"].target_table == "communes" and walks["tbcustomers"].target_id != walks["tbcommunes"].target_id
    # Nobody is invented, nothing is approved, no old account works
    assert await own_db.scalar(select(func.count(Customer.id))) == customers + 10 and await own_db.scalar(select(func.count(Application.id))) == applications
    letters = (await own_db.execute(select(Letter).where(Letter.state == "IMPORTED", Letter.id.not_in(earlier)))).scalars().all()
    assert len(letters) == 112 and all(x.source_status == "0" and x.issued_at is None for x in letters)
    user = (await own_db.execute(select(User).where(User.username.like("old%")))).scalar_one()
    assert not user.is_active and user.state == "PENDING" and user.password_hash == ""
    # The secrets of the old file are nowhere
    from app.services.access_import import payload
    text = str([payload(r) for r in (await own_db.execute(select(SourceRow).where(SourceRow.batch_id == rows[0].batch_id))).scalars()])
    assert "plain-secret" not in text and "x-secret" not in text
    # A held letter gets its parent and can be loaded
    customer = next(r for r in rows if r.table_name == "tbcustomers" and r.source_key == "5")
    mine = {str(r.id) for r in rows}
    one = next(h for h in held if h["source_row_id"] in mine)
    fixed = await lead.act("exceptions", one, "resolve", decision="LINK_PARENT", resolution="Typing error in the old file", linked_row_id=str(customer.id))
    assert fixed["outcome"]["row_state"] == "CLASSIFIED"
    walk = await lead.create("crosswalks", source_row_id=one["source_row_id"])
    assert (await lead.act("crosswalks", walk, "bind"))["outcome"]["namespace"] == "tbletters"


async def test_a_file_as_the_office_typed_it(people, own_db):
    """The habits of the real file: 21 and 021, dots and `No` in empty boxes, the day of entry as birth date, login names in Khmer."""
    from app.models.geography import District
    from app.models.licensing import Identity, NumberSeries, OperationYear, Store

    lead, tag = await people("migration"), unique("")[-4:]
    year = (await own_db.execute(select(OperationYear).join(NumberSeries, NumberSeries.operation_year_id == OperationYear.id).where(NumberSeries.state == "OPEN").order_by(OperationYear.year_value.desc()).limit(1))).scalar_one().year_value
    person = {"lastnamekh": "សុខ", "firstnamekh": "តេស្ត\u200b", "lastnameen": f"Test{tag}", "gender": "ស្រី"}
    data = json.dumps({
        "tbprovinces": [{"branchcode": 21, "province": "Province", "provincekh": "ខេត្ត"}],
        "tbdistricts": [{"did": f"T{tag}", "district": f"Town {tag}", "districtkh": "ក្រុង", "branchcode": "021"}],
        "tbcommunes": [{"cid": f"T{tag}", "commune": f"Commune {tag}", "communekh": "សង្កាត់", "did": f"T{tag}"}],
        "tbvillages": [{"vid": f"T{tag}", "village": "Kbal Test", "villagekh": "ក្បាល", "cid": f"T{tag}"}],
        "tbusers": [{"uid": 1, "username": "សុខ តេស្ត", "usernameen": f"Sok T{tag.lower()}", "password": "x"}],
        "tbcustomers": [{"cid": 1, "nid": "No", "firstnameen": "A", "dob": "2026-11-18 00:00:00", "bvillage": "...", **person}, {"cid": 2, "nid": "no", "firstnameen": "B", "dob": "1980-02-03 00:00:00", **person},
                        {"cid": 3, "nid": "110099887 (01)", "firstnameen": "C", "dob": "1981-02-03 00:00:00", **person}],
        "tbletters": [{"lid": 1, "cid": 1, "letterno": 870, "status": 0, "licenceyear": year, "companyname": "Shop", "storenoen": "…", "storenokh": "...", "descriptionen": "…", "dateen": "2026-11-18 00:00:00", "communeen": f"T{tag}", "villageen": "KBAL TEST"}],
    }, ensure_ascii=False).encode()
    batch = await upload(lead, data)
    await lead.act("batches", batch, "stage")
    assert (await lead.act("batches", batch, "classify-rows"))["outcome"]["held"] == 0
    assert (await lead.act("batches", batch, "load"))["outcome"] == {"loaded": 9, "held": 0}
    assert await own_db.scalar(select(func.count(District.id)).where(District.district_code == f"T{tag}")) == 1
    found = {c.given_en: c for c in (await own_db.execute(select(Customer).where(Customer.family_en == f"Test{tag}"))).scalars()}
    assert found["A"].dob is None and str(found["B"].dob) == "1980-02-03" and found["A"].given_kh == "តេស្ត" and found["A"].gender == "FEMALE"
    numbers = (await own_db.execute(select(Identity).where(Identity.customer_id.in_([c.id for c in found.values()])))).scalars().all()
    assert [n.customer_id for n in numbers] == [found["C"].id]
    letter = (await own_db.execute(select(Letter).where(Letter.customer_id == found["A"].id))).scalar_one()
    store = await own_db.get(Store, letter.store_id)
    assert letter.date_en == "18 November 2026" and letter.description_en is None and store.store_no_en is None and store.village_id
    assert await own_db.scalar(select(NumberSeries.last_value).join(OperationYear, OperationYear.id == NumberSeries.operation_year_id).where(OperationYear.year_value == year, NumberSeries.state == "OPEN")) >= 870
    user = (await own_db.execute(select(User).where(User.username == f"sok.t{tag.lower()}"))).scalar_one()
    assert user.full_name_km == "សុខ តេស្ត" and not user.is_active


async def test_the_lists_of_the_office_show_the_imported_letters(people, own_db):
    """The districts, holders and counts of the old reports (Appendix K): 21 = 021, men are men, and unverified letters are marked."""
    from app.models.geography import District
    from app.models.licensing import NumberSeries, OperationYear

    lead, intake, analyst, tag = await people("migration"), await people("intake"), await people("analyst"), unique("")[-4:]
    year = (await own_db.execute(select(OperationYear).join(NumberSeries, NumberSeries.operation_year_id == OperationYear.id).where(NumberSeries.state == "OPEN").order_by(OperationYear.year_value.desc()).limit(1))).scalar_one().year_value
    letter = {"status": 0, "licenceyear": year, "companyname": f"Shop {tag}", "storenokh": "...", "descriptionkh": "ផ្សារ", "villagekh": "ក្បាល", "villageen": "Kbal", "districten": f"L{tag}", "provincekh": "21"}
    data = json.dumps({
        "tbprovinces": [{"branchcode": "021", "province": "Province", "provincekh": "ខេត្ត"}],
        "tbdistricts": [{"did": f"L{tag}", "district": f"Town {tag}", "districtkh": "ប៉ោយប៉ែត", "details": "ក្រុង", "branchcode": 21}],
        "tbcommunes": [{"cid": f"L{tag}", "commune": f"Commune {tag}", "communekh": "អូរជ្រៅ", "details": "សង្កាត់", "did": f"L{tag}"}],
        "tbcustomers": [{"cid": 1, "lastnameen": f"List{tag}", "firstnameen": "Man", "lastnamekh": "សុខ", "firstnamekh": "ប្រុស", "gender": "ប្រុស", "dob": "1980-02-03 00:00:00", "phonenumber": "000 111 222"}],
        "tbletters": [{"lid": 1, "cid": 1, "letterno": 9, "dateen": "2024-03-31 00:00:00", "communekh": f"L{tag}", "communeen": f"L{tag}", "districtkh": f"L{tag}", **letter},
                      {"lid": 2, "cid": 1, "letterno": 10, "dateen": "2024-03-01 00:00:00", "communekh": f"L{tag}", "communeen": f"L{tag}", "districtkh": f"L{tag}", **letter},
                      {"lid": 3, "cid": 1, "letterno": 8, "dateen": "2024-03-02 00:00:00", "communekh": "gone", "communeen": "gone", "districtkh": f"L{tag}", **letter},
                      {"lid": 4, "cid": 1, "letterno": 11, "dateen": "2024-04-01 00:00:00", "communekh": f"L{tag}", "communeen": f"L{tag}", "districtkh": f"L{tag}", **letter}],
    }, ensure_ascii=False).encode()
    before = await analyst.get("/monthly-rows/legacy-comparison")
    batch = await upload(lead, data)
    for action in ("stage", "classify-rows", "load"):
        done = await lead.act("batches", batch, action)
    assert done["outcome"]["held"] == 0
    after = await analyst.get("/monthly-rows/legacy-comparison")
    assert after["in_the_old_report"] == before["in_the_old_report"] + 3 and after["left_out_by_the_joins"] == before["left_out_by_the_joins"] + 1       # one commune is unknown

    district = await own_db.scalar(select(District.id).where(District.district_code == f"L{tag}"))
    query = f"date_from=2024-03-01&date_to=2024-03-31&district_id={district}"
    listed = await intake.get(f"/reports/RPT-21?{query}")
    rows = [dict(zip(listed["columns"], r)) for r in listed["rows"]]
    assert [(r["No."], r["Letter no."]) for r in rows] == [(1, "10"), (2, "9"), (3, "8")]          # the first and the last day count, the highest number comes first
    assert rows[0] | {} == {"No.": 1, "Letter no.": "10", "Name (Khmer)": "សុខ ប្រុស", "Name (English)": f"List{tag} Man", "Gender": "MALE", "Age": 44, "Phone": "000 111 222", "Address": "ភូមិក្បាល សង្កាត់អូរជ្រៅ ក្រុងប៉ោយប៉ែត",
                            "Stall number": "", "Trading name": f"Shop {tag}", "Notes": "ផ្សារ", "State": "IMPORTED"}
    everybody = await intake.get("/reports/RPT-20?date_from=2024-03-01&date_to=2024-03-31")
    assert len([r for r in everybody["rows"] if r[2] == f"List{tag} Man" and r[4] == 1980]) == 3
    for code, more in (("RPT-20", "date_from=2024-03-01&date_to=2024-03-31"), ("RPT-21", query), ("RPT-21", "date_from=1990-01-01&date_to=1990-01-05")):
        assert (await intake.get(f"/reports/{code}?{more}&format=pdf")).content.startswith(b"%PDF")
    assert f"Shop {tag}" in (await intake.get(f"/reports/RPT-21?{query}&format=csv")).text
    assert (await intake.get(f"/reports/RPT-20?district_id={district}", 422))["code"] == "ERR_VALIDATION_FAILED"
    # Names and telephone numbers only for people who may see applicants
    for who in ("analyst", "auditor", "registrar"):
        person = await people(who)
        await person.get("/reports/RPT-20", 403)
        assert not {"RPT-20", "RPT-21"} & {r["code"] for r in await person.get("/reports")}
    offered = next(r for r in await intake.get("/reports") if r["code"] == "RPT-21")
    assert str(district) in {d["id"] for d in offered["districts"]}

    # Once verified, the letters stand under their district in the monthly report
    approver = await people("approver")
    for number in ("10", "9"):
        row = next(x for x in await approver.get(f"/letters?q={number}&page_size=100") if x["letter_no"] == number and x["civil_date"].startswith("2024-03"))
        await approver.act("letters", row, "verify", source_ref="Register, page 1")
    period = await analyst.create("periods", starts_on="2024-03-01")
    run = await analyst.act("report-runs", await analyst.create("report-runs", period_id=period["id"], district_id=str(district)), "freeze")
    assert run["extra"]["totals"]["imported"] == 2 and {x["district"] for x in run["extra"]["letters"]} == {f"L{tag}"}


async def test_the_import_makes_no_duplicates_of_its_own(people, own_db):
    """Several letters of one person share one company; the same name twice becomes a case for a person to decide."""
    from app.models.licensing import Company, DuplicateCase, Store

    lead, tag = await people("migration"), unique("")[-5:]
    data = json.dumps({
        "tboperationyear": [{"id": 1, "operationyear": "2019"}],
        "tbcustomers": [{"cid": 1, "lastnamekh": f"សុខ{tag}", "firstnamekh": "ដារ៉ា", "lastnameen": f"Dup{tag}", "firstnameen": "A"}, {"cid": 2, "lastnamekh": f"សុខ{tag}", "firstnamekh": "ដារ៉ា\u200b", "lastnameen": f"Dup{tag}", "firstnameen": "B"},
                        {"cid": 3, "lastnamekh": f"ចាន់{tag}", "firstnamekh": "ដារ៉ា", "lastnameen": f"Dup{tag}", "firstnameen": "C"}],
        "tbletters": [{"lid": n, "cid": 1, "letterno": 9000 + n, "status": 0, "licenceyear": "2019", "companyname": name, "dateen": "2019-02-01"} for n, name in enumerate(("Lotus Shop", "Lotus  Shop\u200b", "Other"), 1)],
    }, ensure_ascii=False).encode()
    batch = await upload(lead, data)
    for action in ("stage", "classify-rows", "load"):
        done = await lead.act("batches", batch, action)
    assert done["outcome"]["held"] == 0
    found = {c.given_en: c.id for c in (await own_db.execute(select(Customer).where(Customer.family_en == f"Dup{tag}"))).scalars()}
    companies = (await own_db.execute(select(Company).where(Company.customer_id == found["A"]))).scalars().all()
    assert sorted(c.trading_name for c in companies) == ["Lotus Shop", "Other"]
    assert await own_db.scalar(select(func.count(Store.id)).where(Store.company_id.in_([c.id for c in companies]))) == 3      # each letter keeps its own place
    cases = (await own_db.execute(select(DuplicateCase).where(DuplicateCase.other_ref.in_(found.values()) | DuplicateCase.customer_id.in_(found.values())))).scalars().all()
    assert [{c.customer_id, c.other_ref} for c in cases] == [{found["A"], found["B"]}] and cases[0].state == "DRAFT"


async def test_the_window_and_the_file_are_checked(people, monkeypatch):
    lead = await people("migration")
    assert (await upload(lead, b"abc", "old.exe", 422))["code"] == "ERR_VALIDATION_FAILED"
    batch = await upload(lead, b"{not json")
    assert (await lead.act("batches", batch, "stage", 422))["code"] == "UNREADABLE_FILE"
    monkeypatch.setattr(get_settings(), "ACCESS_IMPORT_ENABLED", False)
    assert (await upload(lead, b"{}", "x.json", 403))["code"] == "IMPORT_DISABLED"
    await upload(await people("registrar"), b"{}", "x.json", 403)


async def test_every_report_in_every_format(people):
    keepers = {"RPT-01": "administrator", "RPT-02": "registrar", "RPT-14": "migration", "RPT-15": "auditor", "RPT-16": "policy", "RPT-17": "language", "RPT-18": "privacy", "RPT-19": "operations"}
    for code, name in keepers.items():
        who = await people(name)
        report = await who.get(f"/reports/{code}?date_from=2026-01-01")
        assert report["rows"] and all(len(r) == len(report["columns"]) for r in report["rows"]), code
        for kind, start in (("csv", b"\xef\xbb\xbf"), ("xlsx", b"PK"), ("pdf", b"%PDF")):
            file = await who.get(f"/reports/{code}?format={kind}&date_from=2026-01-01")
            assert file.content.startswith(start), (code, kind)
    await (await people("intake")).get("/reports/RPT-15", 403)

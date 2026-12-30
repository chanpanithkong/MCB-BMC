"""M03 Applicant register, M04 Business premises, M05 Application intake (TS-011 to TS-025)."""
import re
import asyncio
import io
import struct
import uuid
from datetime import date, timedelta

import pytest
import pytest_asyncio
from PIL import Image
from sqlalchemy import func, select, text

from app.core.config import get_settings
from app.core.database import Base, engine
from app.models.auth import AuditLog, Notification
from app.models.languages import NameForm
from app.models.licensing import Address, Alias, Customer, Evidence, Identity, Store, Submission
from app.models.oversight import Event
from app.resources.privacy import erase
from app.services import attachments
from app.services.housekeeping import scan_waiting_files
from app.services.storage_service import load_object
from app.services.upgrade import upgrade
from tests.conftest import API, home_id, unique

pytestmark = pytest.mark.asyncio
TODAY = date.today()
VIRUS = b"harmless-test-marker"
YEARS = iter(range(2031, 2099))


@pytest_asyncio.fixture
async def scanner(monkeypatch):
    """Speaks the protocol of ClamAV; everything with the marker is a find."""
    async def answer(reader, writer):
        assert await reader.readexactly(10) == b"zINSTREAM\0"
        data = b""
        while size := struct.unpack("!I", await reader.readexactly(4))[0]:
            data += await reader.readexactly(size)
        writer.write(b"stream: Test.Marker FOUND\0" if VIRUS in data else b"stream: OK\0")
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(answer, "127.0.0.1", 0)
    monkeypatch.setattr(get_settings(), "SCANNER_HOST", "127.0.0.1")
    monkeypatch.setattr(get_settings(), "SCANNER_PORT", server.sockets[0].getsockname()[1])
    yield server
    server.close()


def pdf(mark: str = "") -> bytes:
    return b"%PDF-1.4\n" + (mark or unique()).encode() + b"\n%%EOF\n"


async def village(who, code="01020101"):
    return (await who.get(f"/lookups/villages?q={code}"))[0]["id"]


async def person(who, **fields):
    return await who.create("customers", **{"family_kh": "សុខ", "given_kh": "ក", "family_en": unique("Sok"), "given_en": "Dara", **fields})


async def shop(who, customer, code="01020101", name="Shop", en="007", kh="០០៧"):
    company = await who.create("companies", customer_id=customer["id"], trading_name=name)
    return await who.create("stores", company_id=company["id"], village_id=await village(who, code), store_no_en=en, store_no_kh=kh)


async def open_year(who, office, **fields):
    row = await who.create("operation-years", **{"jurisdiction_id": office["id"], "year_value": str(next(YEARS)), "opens_on": str(TODAY - timedelta(days=5)), "closes_on": str(TODAY + timedelta(days=60)), **fields})
    return await who.act("operation-years", row, "open")


async def item(who, year, kind, code, mandatory=True):
    return await who.create("requirements", operation_year_id=year["id"], request_kind=kind, item_code=code, name_en=code.title(), name_kh="ឯកសារ", mandatory=mandatory)


async def upload(who, case, position, data=None, name="card.pdf", status=201):
    return await who.call("POST", "/evidence/upload", status, data={"application_id": case["id"], "requirement_id": position["id"]}, files={"file": (name, data or pdf(), "application/pdf")})


async def ready_case(people, office):
    """A person, a store, an open year with one mandatory position, and an application in preparation."""
    intake = await people("intake")
    customer = await person(intake)
    store, year = await shop(intake, customer), await open_year(intake, office)
    position = await intake.act("requirements", await item(intake, year, "NEW", "IDENTITY"), "publish")
    case = await intake.create("applications", customer_id=customer["id"], store_id=store["id"], operation_year_id=year["id"], request_kind="NEW")
    return intake, customer, store, year, position, case


# ─── M03 ───────────────────────────────────────────────────────────────────
async def test_ac021_a_future_birth_date_fails_and_no_age_does(people, own_db):
    intake = await people("intake")
    today = date.fromisoformat((await intake.get("/auth/me"))["today"])
    error = await intake.create("customers", 422, family_kh="ក", given_kh="ខ", dob=str(today + timedelta(days=1)))
    assert error["details"][0]["field"] == "dob"
    newborn = await person(intake, dob=str(today))
    assert (await intake.act("customers", newborn, "check"))["state"] == "CHECKED"
    # A date from the old database reaches the check as well
    old = Customer(family_kh="ក", given_kh="ខ", dob=today + timedelta(days=1), state="LEGACY")
    own_db.add(old)
    await own_db.commit()
    error = await intake.act("customers", {"id": str(old.id)}, "check", 422)
    assert error["code"] == "FUTURE_BIRTH_DATE" and error["details"][0]["field"] == "dob"
    changed = await intake.patch("customers", await intake.get(f"/customers/{newborn['id']}"), phone="011 000 111")
    assert changed["state"] == "DRAFT"


async def test_intake_asks_only_for_fields_with_a_published_purpose(people, office, own_db):
    from app.models.privacy import DataPolicy

    intake = await people("intake")
    error = await intake.create("customers", 422, family_en="Only", given_en="Latin")
    assert {d["field"] for d in error["details"]} == {"family_kh", "given_kh"}
    policy = (await own_db.execute(select(DataPolicy).where(DataPolicy.purpose_code == "LICENSING", DataPolicy.state == "PUBLISHED"))).scalars().first()
    scope = list(policy.field_scope)
    policy.field_scope = [f for f in scope if f != "nationality"]
    await own_db.commit()
    try:
        error = await intake.create("customers", 422, family_kh="ក", given_kh="ខ", nationality="Cambodian")
        assert error["code"] == "FIELD_NOT_APPROVED" and error["details"][0]["field"] == "nationality"
    finally:
        policy.field_scope = scope
        await own_db.commit()


async def test_ac023_two_identical_keys_give_one_masked_candidate(people, own_db):
    intake = await people("intake")
    a, b, number = await person(intake), await person(intake), "012 345 987"
    first = await intake.create("identities", customer_id=a["id"], national_id=number)
    second = await intake.create("identities", customer_id=b["id"], national_id="០១២-៣៤៥-៩៨៧")
    done = await intake.act("identities", second, "match")
    assert len(done["outcome"]["candidates"]) == 1 and done["outcome"]["candidates"][0]["number"] == "•••987"
    again = await intake.act("identities", second, "match")
    assert again["outcome"]["candidates"][0]["duplicate_case"] == done["outcome"]["candidates"][0]["duplicate_case"]
    everything = str([first, second, done, await intake.get(f"/identities?q={first['id']}"), await intake.get(f"/customers/{a['id']}")])
    typed = re.sub(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}|\d{4}-\d\d-\d\dT[\d:.+Z]+", "", everything)       # random references and times can hold any three digits
    assert "345" not in typed and "national_id" not in first
    # Neither the change log, the events nor the stored row shows it
    logs = str([(r.new_values, r.old_values) for r in (await own_db.execute(select(AuditLog).where(AuditLog.entity_type == "identities"))).scalars()])
    stored = (await own_db.execute(select(Identity).where(Identity.customer_id == Identity.customer_id))).scalars().all()
    assert "012 345" not in logs and "012345987" not in logs and all(s.nid_match_key not in logs and s.nid_ciphertext not in logs for s in stored)
    assert (await intake.create("identities", 409, customer_id=a["id"], national_id="012345987"))["code"] == "DUPLICATE_IDENTITY"
    # The same number in another authority is another key
    from app.core.security import match_key
    assert match_key("a", number) != match_key("b", number)


async def test_ac025_a_new_residence_leaves_the_birth_place(people):
    intake = await people("intake")
    who = await person(intake)
    birth = await intake.create("addresses", customer_id=who["id"], address_kind="BIRTH", village_id=await village(intake, "02010101"))
    home = await intake.create("addresses", customer_id=who["id"], address_kind="CURRENT", village_id=await village(intake, "01020101"), house_no=" 12 A")
    before = (await intake.act("addresses", birth, "confirm"))["outcome"]["path"]
    assert len(before) == 4 and (await intake.act("addresses", home, "confirm"))["house_no"] == " 12 A"
    moved = await intake.create("addresses", customer_id=who["id"], address_kind="CURRENT", village_id=await village(intake, "01010101"))
    assert (await intake.act("addresses", moved, "confirm"))["outcome"]["replaced"] == 1
    assert (await intake.get(f"/addresses/{birth['id']}"))["extra"]["path"] == before and (await intake.get(f"/addresses/{birth['id']}"))["state"] == "CONFIRMED"
    assert (await intake.get(f"/addresses/{home['id']}"))["state"] == "SUPERSEDED"
    assert (await intake.patch("addresses", await intake.get(f"/addresses/{moved['id']}"), 409, house_no="1"))["code"] == "INVALID_STATE"


async def test_ac027_another_spelling_finds_the_person_once(people):
    intake = await people("intake")
    who, word = await person(intake, family_kh="សុខា"), unique("SOKH")
    for spelling in (f"{word} Dara", f"{word.lower()} dararith"):
        row = await intake.create("aliases", customer_id=who["id"], spelling=spelling, locale="en")
        assert await intake.get(f"/customers?q={spelling}") == []       # not before it is indexed
        await intake.act("aliases", row, "index")
    found = await intake.get(f"/customers?q={word}")
    assert [f["id"] for f in found] == [who["id"]] and found[0]["family_kh"] == "សុខា"
    assert [c["id"] for c in await intake.get(f"/lookups/customers?q={word}")] == [who["id"]]
    assert [f["id"] for f in await intake.get(f"/customers?q={who['family_en']} Dara")] == [who["id"]]


async def test_ac029_two_people_with_one_telephone_stay_apart_until_a_decision(people):
    intake = await people("intake")
    a, b = await person(intake, phone="088 777 6655"), await person(intake, phone="0887776655")
    checked = await intake.act("customers", a, "check")
    assert checked["outcome"]["possible_duplicates"] == [{"reference": f"#{b['id'][:8]}", "reasons": ["SAME_PHONE"]}]
    assert "continue_with" not in checked["extra"]
    case = await intake.create("duplicate-cases", customer_id=a["id"], other_ref=b["id"], reason="Same telephone")
    assert (await intake.create("duplicate-cases", 409, customer_id=b["id"], other_ref=a["id"], reason="Again"))["code"] == "DUPLICATE_CASE_OPEN"
    assert "continue_with" not in (await intake.get(f"/customers/{b['id']}"))["extra"]
    error = await intake.post(f"/duplicate-cases/{case['id']}/resolve", {"row_version": case["row_version"], "parameters": {"decision": "SAME_PERSON"}}, 422)
    assert error["details"][0]["field"].endswith("notes")
    await intake.act("duplicate-cases", case, "resolve", decision="SAME_PERSON", notes="Both cards show one person")
    linked = await intake.get(f"/customers/{b['id']}")
    assert linked["extra"]["continue_with_reference"] == a["id"] and linked["family_en"] == b["family_en"]
    assert (await intake.create("companies", 409, customer_id=b["id"], trading_name="x"))["code"] == "APPLICANT_CLOSED"
    # A later decision takes the link away again
    case = await intake.create("duplicate-cases", customer_id=a["id"], other_ref=b["id"], reason="New papers")
    await intake.act("duplicate-cases", case, "resolve", decision="DIFFERENT_PEOPLE", notes="Two cards")
    assert "continue_with" not in (await intake.get(f"/customers/{b['id']}"))["extra"]


# ─── M04 ───────────────────────────────────────────────────────────────────
async def test_ac031_two_spaces_in_a_name_survive(people):
    intake = await people("intake")
    name = f"Golden  Lotus {unique()} "
    row = await intake.create("companies", customer_id=(await person(intake))["id"], trading_name=name)
    assert (await intake.act("companies", row, "verify", 422, as_written=name.replace("  ", " ")))["code"] == "NAME_DIFFERS"
    done = await intake.act("companies", row, "verify", as_written=name)
    assert done["outcome"]["preview"] == name == done["trading_name"] == done["extra"]["preview"]


async def test_ac033_both_stall_numbers_keep_their_own_digits(people):
    intake = await people("intake")
    store = await shop(intake, await person(intake))
    done = await intake.act("stores", store, "check")
    assert done["outcome"]["layouts"] == {"en": "007", "km": "០០៧"} and done["local_numbers"] == {"en": "007", "km": "០០៧"}
    half = await shop(intake, await person(intake), en="7", kh=None)
    error = await intake.act("stores", half, "check", 422)
    assert [d["field"] for d in error["details"]] == ["store_no_kh"] and (await intake.get(f"/stores/{half['id']}"))["store_no_kh"] is None
    assert (await intake.patch("stores", half, store_no_kh="៧"))["local_numbers"] == {"en": "7", "km": "៧"}


async def test_ac035_a_missing_khmer_line_gives_one_correction(people):
    intake = await people("intake")
    store = await shop(intake, await person(intake))
    row = await intake.create("site-addresses", store_id=store["id"], line_en="Stall 007, Phnom Penh")
    error = await intake.act("site-addresses", row, "confirm", 422)
    assert error["code"] == "ADDRESS_LINE_MISSING" and [d["field"] for d in error["details"]] == ["line_kh"]
    assert (await intake.get(f"/stores/{store['id']}"))["extra"]["ready_for_a_certificate"] is False
    await intake.act("site-addresses", await intake.patch("site-addresses", row, line_kh="តូបលេខ ០០៧ ភ្នំពេញ"), "confirm")
    assert (await intake.get(f"/stores/{store['id']}"))["extra"]["ready_for_a_certificate"] is True


async def test_ac037_ac039_a_move_leaves_the_home_and_ends_the_inspection(people):
    intake = await people("intake")
    who = await person(intake)
    home = await intake.create("addresses", customer_id=who["id"], address_kind="CURRENT", village_id=await village(intake, "01020101"))
    home = await intake.act("addresses", home, "confirm")
    store = await intake.act("stores", await shop(intake, who), "check")
    line = await intake.act("site-addresses", await intake.create("site-addresses", store_id=store["id"], line_en="Here", line_kh="ទីនេះ"), "confirm")
    assert (await intake.create("site-checks", 422, store_id=store["id"], checked_on=str(TODAY + timedelta(days=2)), outcome="PASSED"))["details"][0]["field"] == "checked_on"
    check = await intake.act("site-checks", await intake.create("site-checks", store_id=store["id"], checked_on=str(TODAY - timedelta(days=1)), outcome="PASSED"), "complete")
    assert check["location_version"] == 1 and (await intake.get(f"/stores/{store['id']}"))["extra"]["inspection"]["outcome"] == "PASSED"
    assert (await intake.patch("stores", await intake.get(f"/stores/{store['id']}"), 409, store_no_en="8"))["code"] == "INVALID_STATE"
    later = await intake.create("site-changes", store_id=store["id"], effective_on=str(TODAY + timedelta(days=3)), new_village_id=await village(intake, "02010101"), reason="Later")
    assert (await intake.act("site-changes", later, "apply", 409))["code"] == "NOT_YET_EFFECTIVE"
    move = await intake.create("site-changes", store_id=store["id"], effective_on=str(TODAY), new_village_id=await village(intake, "02010101"), new_store_no_en="033", new_store_no_kh="០៣៣", reason="New market")
    done = await intake.act("site-changes", move, "apply")
    assert done["outcome"]["location_version"] == 2 and done["outcome"]["inspections_invalidated"] == 1
    after = await intake.get(f"/stores/{store['id']}")
    assert after["extra"]["path"][0]["code"] == "002" and after["store_no_kh"] == "០៣៣" and after["extra"]["inspection"] is None and not after["extra"]["ready_for_a_certificate"]
    assert (await intake.get(f"/site-checks/{check['id']}"))["state"] == "INVALIDATED" and (await intake.get(f"/site-addresses/{line['id']}"))["state"] == "SUPERSEDED"
    same = await intake.get(f"/addresses/{home['id']}")
    assert same["row_version"] == home["row_version"] and same["extra"]["path"][0]["code"] == "001"
    assert (await intake.create("site-checks", 422, store_id=store["id"], checked_on=str(TODAY - timedelta(days=1)), outcome="PASSED"))["code"] == "BEFORE_LAST_MOVE"


# ─── M05 ───────────────────────────────────────────────────────────────────
async def test_ac041_a_second_open_window_fails(people, office):
    intake = await people("intake")
    year = await open_year(intake, office)
    again = await intake.create("operation-years", jurisdiction_id=office["id"], year_value=year["year_value"], opens_on=str(TODAY), closes_on=str(TODAY + timedelta(days=9)))
    assert (await intake.act("operation-years", again, "open", 409))["code"] == "YEAR_WINDOW_OVERLAP"
    await intake.act("operation-years", year, "close")
    assert (await intake.act("operation-years", again, "open", 409))["code"] == "YEAR_WINDOW_OVERLAP"       # today belongs to the closed window
    later = await intake.patch("operation-years", again, opens_on=str(TODAY + timedelta(days=1)))
    assert (await intake.act("operation-years", later, "open"))["state"] == "OPEN"
    assert (await intake.create("operation-years", 422, jurisdiction_id=office["id"], year_value="2030", opens_on="2030-02-01", closes_on="2030-01-01"))["details"][0]["field"] == "closes_on"


async def test_ac043_the_store_belongs_to_the_applicant_and_the_year_is_open(people, office):
    intake = await people("intake")
    mine, other = await person(intake), await person(intake)
    s1, s2, year = await shop(intake, mine), await shop(intake, other), await open_year(intake, office)
    error = await intake.create("applications", 422, customer_id=mine["id"], store_id=s2["id"], operation_year_id=year["id"], request_kind="NEW")
    assert error["code"] == "STORE_NOT_OWNED" and error["details"][0]["field"] == "store_id"
    case = await intake.create("applications", customer_id=mine["id"], store_id=s1["id"], operation_year_id=year["id"], request_kind="NEW")
    assert (await intake.patch("applications", case, 422, store_id=s2["id"]))["code"] == "STORE_NOT_OWNED"
    done = await intake.act("applications", case, "submit")
    assert done["state"] == "SUBMITTED" and done["submitted_at"] and "The store is not checked yet" in done["outcome"]["advice"]
    twin = await intake.create("applications", customer_id=mine["id"], store_id=s1["id"], operation_year_id=year["id"], request_kind="NEW")
    assert (await intake.act("applications", twin, "submit", 409))["code"] == "DUPLICATE_APPLICATION"
    future = await open_year(intake, office, opens_on=str(TODAY + timedelta(days=10)))
    early = await intake.create("applications", customer_id=mine["id"], store_id=s1["id"], operation_year_id=future["id"], request_kind="NEW")
    assert (await intake.act("applications", early, "submit", 409))["code"] == "YEAR_NOT_OPEN"
    await (await people("reviewer")).act("applications", early, "submit", 403)


async def test_ac045_two_lists_with_their_own_versions(people, office):
    intake = await people("intake")
    year = await open_year(intake, office)
    assert (await intake.create("requirements", 422, operation_year_id=year["id"], request_kind="NEW", item_code="PRIOR_LETTER", name_en="x", name_kh="x"))["code"] == "RENEWAL_ITEM_ONLY"
    renewal = await item(intake, year, "RENEWAL", "IDENTITY")
    assert (await intake.act("requirements", renewal, "publish", 422))["code"] == "PRIOR_LETTER_MISSING"
    prior = await item(intake, year, "RENEWAL", "PRIOR_LETTER")
    assert (await intake.act("requirements", renewal, "publish"))["outcome"] == {"version": 1, "published": ["IDENTITY", "PRIOR_LETTER"]}
    first = await intake.act("requirements", await item(intake, year, "NEW", "IDENTITY"), "publish")
    second = await intake.act("requirements", await item(intake, year, "NEW", "TAX_CERTIFICATE"), "publish")
    assert first["from_version"] == 1 and second["outcome"]["version"] == 2
    assert [i["item_code"] for i in second["extra"]["checklist_today"]] == ["IDENTITY", "TAX_CERTIFICATE"]
    assert (await intake.get(f"/requirements/{renewal['id']}"))["extra"]["checklist_version"] == 1
    assert (await intake.act("requirements", second, "end"))["outcome"]["version"] == 3
    assert (await intake.act("requirements", prior, "end", 409))["code"] == "PRIOR_LETTER_MISSING"


async def test_ac047_a_clean_file_for_one_position(people, office, scanner, own_db, client):
    intake, customer, store, year, position, case = await ready_case(people, office)
    second = await intake.act("requirements", await item(intake, year, "NEW", "PREMISES", mandatory=False), "publish")
    assert (await intake.act("applications", case, "submit", 409))["details"]["outstanding"] == [{"item_code": "IDENTITY", "status": "MISSING"}]
    data = pdf()
    row = await upload(intake, case, position, data)
    assert row["scan_result"] == "CLEAN" and row["digest"] == attachments.digest(data) and data.decode("latin1") not in str(row)
    await intake.act("evidence", row, "reject", reason="Not readable")
    status = (await intake.get(f"/applications/{case['id']}"))["extra"]["checklist"]
    assert next(p for p in status if p["item_code"] == "IDENTITY")["status"] == "REJECTED"
    assert (await intake.act("applications", case, "submit", 409))["code"] == "EVIDENCE_OUTSTANDING"
    good = await intake.act("evidence", await upload(intake, case, position, data), "accept")
    assert (await intake.act("evidence", await upload(intake, case, second, data), "accept", 409))["code"] == "ATTACHMENT_ALREADY_BOUND"
    better = await intake.act("evidence", await upload(intake, case, position), "accept")
    assert better["outcome"]["replaced"] == 1 and (await intake.get(f"/evidence/{good['id']}"))["state"] == "SUPERSEDED"
    # Opening it: a link for two minutes, only for people who work on the case
    link = await intake.post(f"/evidence/{better['id']}/link")
    answer = await client.get(f"{API}/evidence/file", params={"grant": link["grant"]})
    assert answer.status_code == 200 and attachments.digest(answer.content) == better["digest"] and answer.headers["x-content-type-options"] == "nosniff"
    assert (await client.get(f"{API}/evidence/file", params={"grant": link["grant"][:-8] + "AAAAAAA="})).status_code == 410
    await (await people("registrar")).post(f"/evidence/{better['id']}/link", status=403)
    await (await people("analyst")).post(f"/evidence/{better['id']}/link", status=403)
    await (await people("reviewer")).post(f"/evidence/{better['id']}/link")
    # Somebody exchanged the stored file: it is not given out
    stored = (await own_db.execute(select(Evidence).where(Evidence.id == uuid.UUID(better["id"])))).scalar_one()
    from app.services.storage_service import store_object
    await store_object(stored.object_key, pdf("other"), "application/pdf")
    assert (await client.get(f"{API}/evidence/file", params={"grant": link["grant"]})).status_code == 409


async def test_files_are_checked_before_anybody_can_use_them(people, office, scanner, own_db, monkeypatch):
    intake, *_, position, case = await ready_case(people, office)
    for data, name in ((b"MZ program", "card.pdf"), (pdf(), "card.exe"), (pdf(), "card.png"), (b"\x89PNG\r\n\x1a\nbroken", "card.png"), (b"%PDF-1.4 cut", "card.pdf"), (pdf() + b"0" * attachments.MAX_BYTES, "big.pdf")):
        assert (await upload(intake, case, position, data, name, 422))["code"] == "FILE_NOT_ACCEPTED", name
    assert (await intake.create("evidence", 422, application_id=case["id"], requirement_id=position["id"]))["code"] == "UPLOAD_NEEDED"
    # A find is not stored, the position stays open and operations hears of it
    bad = await upload(intake, case, position, b"%PDF-1.4\n" + VIRUS + b"\n%%EOF")
    assert bad["state"] == "REJECTED" and bad["object_key"] == "" and "Test.Marker" in bad["reject_reason"]
    assert await own_db.scalar(select(func.count(Notification.id)).where(Notification.title == "A file with malware was refused")) >= 1
    # A photo loses its hidden data, among them the place
    out, picture = io.BytesIO(), Image.new("RGB", (40, 20), "red")
    exif = Image.Exif()
    exif[0x010E] = "secret place"
    picture.save(out, "JPEG", exif=exif)
    assert b"secret place" in out.getvalue()
    photo = await upload(intake, case, position, out.getvalue(), "..\\..\\my photo.JPG")
    row = (await own_db.execute(select(Evidence).where(Evidence.digest == photo["digest"]))).scalar_one()
    assert photo["file_name"] == "my photo.JPG" and "photo" not in row.object_key and b"secret place" not in await load_object(row.object_key, row.storage)
    # Without the scanner nothing is accepted; when it is back the file is checked by itself
    port = get_settings().SCANNER_PORT
    monkeypatch.setattr(get_settings(), "SCANNER_PORT", 1)
    waiting = await upload(intake, case, position)
    assert waiting["scan_result"] == "NOT_SCANNED"
    assert (await intake.act("evidence", waiting, "accept", 409))["code"] == "NOT_SCANNED"
    assert (await intake.post(f"/evidence/{waiting['id']}/link", status=409))["code"] == "NOT_SCANNED"
    monkeypatch.setattr(get_settings(), "SCANNER_PORT", port)
    assert await scan_waiting_files(own_db) >= 1
    await own_db.commit()
    assert (await intake.act("evidence", waiting, "accept"))["state"] == "ACCEPTED"


async def test_ac049_a_frozen_revision_stays_and_a_correction_makes_the_next(people, office, scanner, own_db):
    intake, customer, store, year, position, case = await ready_case(people, office)
    await intake.act("evidence", await upload(intake, case, position), "accept")
    done = await intake.act("applications", case, "submit")
    assert done["outcome"]["revision_no"] == 1
    first = (await intake.get(f"/submissions?application_id={case['id']}"))[0]
    assert first["state"] == "FROZEN" and first["submitted_by"] == "intake"
    await intake.call("PATCH", f"/submissions/{first['id']}", 405, json={"note": "x", "row_version": 1})
    assert (await intake.act("submissions", first, "freeze", 409))["code"] == "INVALID_STATE"
    assert (await upload(intake, case, position, status=409))["code"] == "REVISION_FROZEN"
    assert (await intake.patch("applications", await intake.get(f"/applications/{case['id']}"), 409, request_kind="RENEWAL"))["code"] == "INVALID_STATE"
    before = await intake.get(f"/submissions/{first['id']}")
    assert before["extra"]["unchanged_since_submission"] and before["extra"]["content"]["premises"]["stall_numbers"]["km"] == "០០៧"
    # The registrar may read intake, but not whose case it is
    assert customer["family_en"] not in str(await (await people("registrar")).get(f"/submissions/{first['id']}"))
    # Correcting revision 1 makes revision 2
    await intake.act("applications", case, "take-back", reason="Wrong stall number")
    await intake.patch("stores", await intake.get(f"/stores/{store['id']}"), store_no_en="008")
    draft = await intake.create("submissions", application_id=case["id"], note="Stall number corrected")
    assert draft["revision_no"] == 2
    second = await intake.act("submissions", draft, "freeze")
    assert second["state"] == "FROZEN" and second["extra"]["content"]["premises"]["stall_numbers"]["en"] == "008"
    after = await intake.get(f"/submissions/{first['id']}")
    assert after["extra"]["content"] == before["extra"]["content"] and after["digest"] == before["digest"]
    now = await intake.get(f"/applications/{case['id']}")
    assert now["state"] == "SUBMITTED" and now["submitted_at"] == done["submitted_at"] and len(now["extra"]["revisions"]) == 2
    assert await own_db.scalar(select(func.count(Notification.id)).where(Notification.title == "Application submitted", Notification.message.contains(case["id"][:8]))) == 2


# ─── Across the modules ────────────────────────────────────────────────────
async def test_sec29_a_clerk_of_one_district_sees_only_that_district(people, office, own_db):
    """The grant decides, on every request: lists, single records, choices, files, new records, start page."""
    from app.core.security import hash_password
    from app.models.auth import Grant, Role, User

    intake, *_, year, position, near = await ready_case(people, office)
    customer = await person(intake)
    away = await shop(intake, customer, "02010101")
    far = await intake.create("applications", customer_id=customer["id"], store_id=away["id"], operation_year_id=year["id"], request_kind="NEW")
    login = unique("clerk").lower()
    user = User(username=login, password_hash=hash_password("District@2026!"), full_name_en="District clerk", division="Counter", position="Clerk", state="ACTIVE", is_active=True)
    own_db.add(user)
    await own_db.flush()
    role = (await own_db.execute(select(Role).where(Role.code == "INTAKE_CLERK"))).scalar_one()
    district = (await intake.get(f"/stores/{near['store_id']}"))["extra"]["path"][1]["code"]
    grant = Grant(user_id=user.id, role_id=role.id, district_code=district, state="ACTIVE", expires_on=TODAY + timedelta(days=9))
    own_db.add(grant)
    await own_db.commit()
    clerk = await people(login, "District@2026!")

    async def sees(path, row, yes):
        assert [r["id"] for r in await clerk.get(f"/{path}?q={row['id']}")] == ([row["id"]] if yes else []), path
        await clerk.get(f"/{path}/{row['id']}", 200 if yes else 404)

    for path, mine, theirs in (("applications", near, far), ("stores", {"id": near["store_id"]}, away)):
        await sees(path, mine, True)
        await sees(path, theirs, False)
    assert away["id"] not in {s["id"] for s in await clerk.get("/lookups/stores?limit=200")}
    await clerk.post(f"/applications/{far['id']}/submit", {"row_version": 1}, 404)
    assert (await clerk.create("site-addresses", 422, store_id=away["id"], line_en="x"))["code"] == "UNKNOWN_REFERENCE"
    assert (await upload(clerk, far, position, status=422))["code"] == "UNKNOWN_REFERENCE"
    company = await clerk.create("companies", customer_id=customer["id"], trading_name="Two places")
    error = await clerk.create("stores", 403, company_id=company["id"], village_id=await village(intake, "02010101"), store_no_en="1")
    assert error["code"] == "OUTSIDE_DISTRICT" and await intake.get(f"/stores?company_id={company['id']}") == []
    await clerk.create("stores", company_id=company["id"], village_id=await village(intake, "01020101"), store_no_en="1")
    value = next(k["value"] for k in (await clerk.get("/dashboard/summary"))["kpis"] if k["label"] == "Applications in preparation")
    assert value < next(k["value"] for k in (await intake.get("/dashboard/summary"))["kpis"] if k["label"] == "Applications in preparation")
    # A grant for a territory counts for everything below it
    top = (await own_db.execute(text("select t.id from territories t where t.local_code = '002' and t.parent_id is null and t.id in (select territory_id from provinces)"))).scalars().first()
    grant.district_code, grant.territory_id = None, top if not isinstance(top, str) else uuid.UUID(top)
    await own_db.commit()
    await sees("applications", far, True)
    await sees("applications", near, False)


async def test_an_erasure_reaches_spellings_files_and_frozen_revisions(people, office, scanner, own_db):
    intake, customer, *_, position, case = await ready_case(people, office)
    await intake.create("identities", customer_id=customer["id"], national_id="998877665")
    await intake.create("addresses", customer_id=customer["id"], address_kind="CURRENT", village_id=await village(intake))
    await intake.act("aliases", await intake.create("aliases", customer_id=customer["id"], spelling="Alias", locale="en"), "index")
    file = await intake.act("evidence", await upload(intake, case, position), "accept")
    await intake.act("applications", case, "submit")
    row = (await own_db.execute(select(Evidence).where(Evidence.digest == file["digest"]))).scalar_one()
    key, storage = row.object_key, row.storage
    assert await load_object(key, storage)
    assert await erase(own_db, f"customers:{customer['id']}")
    await own_db.commit()
    who = uuid.UUID(customer["id"])
    for model in (Identity, Address, Alias, NameForm):
        assert await own_db.scalar(select(func.count(model.id)).where(model.customer_id == who)) == 0
    frozen = (await intake.get(f"/submissions?application_id={case['id']}"))[0]
    assert frozen["state"] == "ERASED" and len(frozen["digest"]) == 64 and customer["family_en"] not in str(await intake.get(f"/submissions/{frozen['id']}"))
    assert await load_object(key, storage) is None and (await intake.get(f"/evidence/{file['id']}"))["file_name"] is None
    assert (await intake.act("customers", customer, "check", 409))["code"] == "RECORD_ERASED"


async def test_registers_of_phase_2(people):
    intake = await people("intake")
    who = await person(intake)
    await shop(intake, who, name="Register  shop")
    assert any(r[4] == who["family_en"] for r in (await intake.get("/reports/RPT-03"))["rows"])
    assert any(r[3] == "Register  shop" for r in (await intake.get("/reports/RPT-04"))["rows"])
    assert (await intake.get("/reports/RPT-05"))["columns"][2] == "Licence year"
    await (await people("registrar")).get("/reports/RPT-03", 403)


async def test_events_name_no_person(people, office, own_db):
    intake = await people("intake")
    who = await person(intake, phone="097 123 9999")
    await intake.act("customers", who, "check")
    await intake.create("aliases", customer_id=who["id"], spelling="Hidden Spelling", locale="en")
    details = str([e.details for e in (await own_db.execute(select(Event).order_by(Event.seq_no.desc()).limit(10))).scalars()])
    logs = str([r.new_values for r in (await own_db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(10))).scalars()])
    for secret in (who["family_en"], "097 123 9999", "Hidden Spelling"):
        assert secret not in details and secret not in logs


async def test_a_database_of_phase_1_gets_the_new_columns():
    """On SQLite with the old shape of two tables; ops/setup.ps1 does the same on PostgreSQL."""
    from sqlalchemy import create_engine, inspect

    old = create_engine("sqlite://")
    with old.begin() as conn:
        conn.execute(text("create table customers (id char(32) primary key, tenant_id char(32), state varchar(25), family_en varchar(200))"))
        conn.execute(text("create table stores (id char(32) primary key, tenant_id char(32), company_id char(32), state varchar(25))"))
        conn.execute(text("insert into customers values ('1', 't', 'VERIFIED', 'Keo')"))
        conn.execute(text("insert into stores values ('1', 't', 'c', 'ACTIVE')"))
        added = upgrade(conn)
        Base.metadata.create_all(conn)
        assert "customers.linked_to_id" in added and "stores.location_version" in added
        assert conn.execute(text("select state, family_en from customers")).one() == ("CHECKED", "Keo")
        assert conn.execute(text("select state, location_version from stores")).one() == ("CHECKED", 1)
        assert "submissions" in inspect(conn).get_table_names() and upgrade(conn) == []
    assert engine is not None and await home_id()

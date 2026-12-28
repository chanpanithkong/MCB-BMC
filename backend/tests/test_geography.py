"""M02 Administrative geography."""
import io

import pytest
from openpyxl import load_workbook

from tests.conftest import API, unique

pytestmark = pytest.mark.asyncio


async def place(registrar, path, field, parent=None, name="Place", confirm=None):
    code = unique("0")
    row = await registrar.create(path, name_kh="ភូមិ", name_en=name, **{field: code}, **(parent or {}))
    return await registrar.act(path, row, confirm) if confirm else row


async def branch(registrar, village="Same Name"):
    p = await place(registrar, "provinces", "branch_code", confirm="publish")
    d = await place(registrar, "districts", "district_code", {"province_id": p["id"]}, confirm="validate")
    c = await place(registrar, "communes", "commune_code", {"district_id": d["id"]}, confirm="verify")
    v = await place(registrar, "villages", "village_code", {"commune_id": c["id"]}, village, "resolve")
    return p, d, c, v


async def test_ac011_leading_zeros_stay(people):
    registrar = await people("registrar")
    code = "00" + unique("")[:6]
    row = await registrar.create("provinces", branch_code=code, name_kh="ខេត្ត", name_en="Zero")
    assert (await registrar.act("provinces", row, "publish"))["branch_code"] == code
    file = await registrar.get("/geography/export")
    codes = [r[0] for r in load_workbook(io.BytesIO(file.content))["Provinces"].iter_rows(min_row=2, values_only=True)]
    assert code in codes and "001" in codes
    # The same file comes back without a change, a new line comes in as it is written
    book = load_workbook(io.BytesIO(file.content))
    fresh = "000" + unique("")[:5]
    book["Provinces"].append([fresh, None, "ថ្មី", "Fresh"])
    out = io.BytesIO()
    book.save(out)
    done = await registrar.call("POST", "/geography/import", files={"file": ("places.xlsx", out.getvalue())})
    assert done["created"] == 1 and done["already_there"] >= 10
    assert (await registrar.get(f"/provinces?q={fresh}"))[0]["branch_code"] == fresh
    book["Villages"].append(["X1", "no-such-commune", "ក", "A"])
    out = io.BytesIO()
    book.save(out)
    error = await registrar.call("POST", "/geography/import", 422, files={"file": ("places.xlsx", out.getvalue())})
    assert error["code"] == "FILE_HAS_FAULTS" and error["details"][0]["sheet"] == "Villages"
    assert (await registrar.create("provinces", 409, branch_code="001", name_kh="ក", name_en="Again"))["code"] == "DUPLICATE_BRANCH_CODE"


async def test_ac013_districts_follow_the_province(people):
    registrar = await people("registrar")
    p1, d1, _, _ = await branch(registrar)
    _, d2, _, _ = await branch(registrar)
    listed = {r["id"] for r in await registrar.get(f"/districts?province_id={p1['id']}")}
    assert listed == {d1["id"]} and d2["id"] not in listed
    assert {c["id"] for c in await registrar.get(f"/lookups/districts?parent={p1['id']}")} == {d1["id"]}


async def test_ac015_a_commune_outside_the_district_is_refused(people):
    registrar = await people("registrar")
    _, d1, c1, _ = await branch(registrar)
    _, d2, _, _ = await branch(registrar)
    error = await registrar.act("communes", c1, "verify", 422, district_id=d2["id"])
    assert error["code"] == "WRONG_PARENT"
    assert (await registrar.patch("communes", c1, 422, district_id=d2["id"]))["code"] == "WRONG_PARENT"
    assert (await registrar.get(f"/communes/{c1['id']}"))["district_id"] == d1["id"]


async def test_ac017_villages_with_one_name_stay_apart(people):
    registrar = await people("registrar")
    name = unique("Twin ")
    _, _, c1, v1 = await branch(registrar, name)
    _, _, c2, v2 = await branch(registrar, name)
    again = await registrar.act("villages", v1, "resolve")
    assert v2["id"] in {s["id"] for s in again["outcome"]["same_name"]} and v1["village_code"] != v2["village_code"]
    assert [p["code"] for p in again["outcome"]["path"]][2] == c1["commune_code"] != c2["commune_code"]


async def test_ac019_a_new_name_does_not_touch_issued_letters(people, own_db):
    from sqlalchemy import select

    from app.models.licensing import LetterSnapshot

    registrar = await people("registrar")
    before = {s.id: (s.digest, str(s.payload_json)) for s in (await own_db.execute(select(LetterSnapshot))).scalars()}
    v = (await branch(registrar, "Old village"))[3]
    today = (await registrar.get("/auth/me"))["today"]
    assert (await registrar.patch("villages", v, 409, name_en="Direct"))["code"] == "INVALID_STATE"
    later = await registrar.create("geo-changes", village_id=v["id"], effective_on="2090-01-01", new_name_kh="ថ្មី", new_name_en="Later", reason="Plan")
    assert (await registrar.act("geo-changes", later, "apply", 409))["code"] == "NOT_YET_EFFECTIVE"
    change = await registrar.create("geo-changes", village_id=v["id"], effective_on=today, new_name_kh="ថ្មី", new_name_en="New village", reason="Decision 5")
    done = await registrar.act("geo-changes", change, "apply")
    assert done["old_name_en"] == "Old village" and (await registrar.get(f"/villages/{v['id']}"))["name_en"] == "New village"
    own_db.expunge_all()
    assert before == {s.id: (s.digest, str(s.payload_json)) for s in (await own_db.execute(select(LetterSnapshot))).scalars()}
    assert (await registrar.act("geo-changes", done, "apply", 409))["code"] == "INVALID_STATE"


async def test_every_confirmed_place_is_in_the_territory_tree(people):
    registrar = await people("registrar")
    *_, v = await branch(registrar)
    node = await registrar.get(f"/territories?q={v['village_code']}")
    assert node[0]["level_no"] == 4
    r = await registrar.client.get(f"{API}/lookups/sessions", headers={"Authorization": f"Bearer {registrar.token}"})
    assert r.status_code == 403

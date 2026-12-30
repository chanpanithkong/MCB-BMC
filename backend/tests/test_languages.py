"""M14 Languages and formats (TS-066 to TS-070)."""
from zoneinfo import ZoneInfo

from fpdf.bidi import BidiParagraph
import pytest
from sqlalchemy import select

from app.models.licensing import Template
from app.services import layouts
from app.services.policy import month_bounds
from tests.conftest import unique
from tests.test_policies import new_office

pytestmark = pytest.mark.asyncio


async def pack(people, office, tag, fallback=None, direction="ltr", publish=True, **texts):
    language = await people("language")
    row = await language.create("locale-packs", jurisdiction_id=office["id"], language_tag=tag, direction=direction, fallback_tag=fallback, strings=texts)
    return await language.act("locale-packs", row, "publish") if publish else row


async def test_ac131_a_missing_text_falls_back_and_a_loop_is_refused(people):
    office, language = await new_office(people), await people("language")
    await pack(people, office, "en", Save="Save", Help="Help")
    ar = await pack(people, office, "ar", "en", "rtl", Save="حفظ")
    out = (await language.act("locale-packs", ar, "resolve", texts=["Save", "Help"]))["outcome"]
    assert out["direction"] == "rtl" and out["texts"]["Save"] == {"text": "حفظ", "language": "ar"} and out["texts"]["Help"] == {"text": "Help", "language": "en"}
    loop = await pack(people, office, "en", "ar", publish=False, Save="Save")
    assert (await language.act("locale-packs", loop, "publish", 422))["code"] == "FALLBACK_LOOP"
    lost = await pack(people, office, "th", "lo", publish=False)
    assert (await language.act("locale-packs", lost, "publish", 422))["code"] == "FALLBACK_MISSING"
    assert (await language.get("/locale-packs/interface?tag=ar"))["texts"]["Help"] == "Help"


async def test_ac132_a_reference_keeps_its_order_between_right_to_left_words(people):
    """The order in which the PDF writer puts the signs on paper. The page does the same with unicode-bidi (globals.css)."""
    assert "KH-007" in BidiParagraph(text="مرجع KH-007 رخصة").get_reordered_string()
    office, language = await new_office(people), await people("language")
    await pack(people, office, "en", Save="Save")
    await pack(people, office, "he", "en", "rtl", Save="שמירה")
    assert (await language.get("/locale-packs/interface?tag=he"))["direction"] == "rtl"


async def test_ac133_ac134_one_name_as_it_is_written(people):
    intake = await people("intake")
    holder = (await intake.get("/lookups/customers"))[0]["id"]
    name = unique("Sothea")
    row = await intake.create("name-forms", customer_id=holder, language_tag="en", display_name=f" {name} ", script_code="Latn", search_aliases=[f"Alias{name}"])
    assert (await intake.act("name-forms", row, "verify", 422))["code"] == "EVIDENCE_REQUIRED"
    done = await intake.act("name-forms", row, "verify", evidence_ref="Passport")
    assert done["display_name"] == name and done["verified_by"] == "intake"
    found = await intake.get(f"/name-forms?q=Alias{name}")
    assert [f["display_name"] for f in found] == [name]
    assert (await intake.create("name-forms", 422, customer_id=holder, language_tag="km", display_name="Latin", script_code="Khmr"))["code"] == "WRONG_SCRIPT"
    # People without a right to applicants see that a record exists, not whose
    assert name not in str(await (await people("analyst")).get("/name-forms?page_size=100"))


async def test_ac135_ac136_the_legal_day_stays_and_a_short_day_loses_nothing(people):
    office, language = await new_office(people), await people("language")
    row = await language.create("format-profiles", jurisdiction_id=office["id"], language_tag="km", calendar_code="gregorian", date_pattern="dd MMMM yyyy", numbering_system="khmr", first_weekday="monday")
    first = (await language.act("format-profiles", row, "preview", civil_date="2027-12-31"))["outcome"]
    again = (await language.call("POST", f"/format-profiles/{row['id']}/preview", json={"row_version": (await language.get(f"/format-profiles/{row['id']}"))["row_version"], "parameters": {"civil_date": "2027-12-31"}}, headers={"X-Timezone": "America/Los_Angeles"}))["outcome"]
    assert first == again and first["stored_date"] == "2027-12-31" and first["display"] == "៣១ ធ្នូ ២០២៧"
    # 28 March 2027 has 23 hours in Berlin: months touch each other, and no hour is in two of them
    zone = ZoneInfo("Europe/Berlin")
    march, april = month_bounds(2027, 3, zone), month_bounds(2027, 4, zone)
    assert march[1] == april[0] and (march[1] - march[0]).total_seconds() / 3600 == 31 * 24 - 1


async def test_ac137_ac138_rounding_and_separate_totals(people):
    language = await people("language")
    usd = (await language.get("/currency-rules?q=USD"))[0]
    out = (await language.act("currency-rules", usd, "quantize", amount="10.1250"))["outcome"]
    assert out == {"input": "10.1250", "amount": "10.13", "currency": "USD", "rule_id": usd["id"]}
    done = await language.post("/currency-rules/totals", {"amounts": ["10.13 USD", "40000 KHR"]})
    assert done["totals"] == {"USD": "10.13", "KHR": "40000"}
    assert (await language.post("/currency-rules/totals", {"amounts": ["5 XAU"]}, 409))["code"] == "NO_CURRENCY_RULE"


async def test_ac139_ac140_release_waits_for_every_proof(people, own_db):
    office = await new_office(people, ("km", "en"))
    language, registrar = await people("language"), await people("registrar")
    packs = {"en": await pack(people, office, "en"), "km": await pack(people, office, "km", "en")}
    templates = {(t.form_kind, t.locale): str(t.id) for t in (await own_db.execute(select(Template).where(Template.variant == "A"))).scalars()}

    async def signed(kind, lang):
        row = await language.create("template-reviews", template_id=templates[(kind, lang)], locale_pack_id=packs[lang]["id"], longest_name="កែវ វិជ្ជា Keo Vichea Sovannara", longest_address="តូបលេខ ០០៧ ផ្លូវលេខ ២៧១ សង្កាត់ផ្សារថ្មីទី១ រាជធានីភ្នំពេញ " * 2)
        made = await language.act("template-reviews", row, "render")
        assert made["state"] == "RENDERED", made["findings"]
        await language.act("template-reviews", row, "sign-proof", 403)
        file = await registrar.get(f"/template-reviews/{row['id']}/proof")
        assert file.content.startswith(b"%PDF")
        return await registrar.act("template-reviews", row, "sign-proof")

    await signed("LICENCE_LETTER", "en")
    await signed("RENEWAL_LETTER", "en")
    body = {"jurisdiction_id": office["id"], "form_kind": "RENEWAL_LETTER"}
    error = await registrar.post("/template-reviews/release-check", body, 409)
    assert error["code"] == "PROOF_MISSING" and error["details"]["missing"] == [{"form_kind": "RENEWAL_LETTER", "variant": "A", "language": "km"}]
    last = await signed("RENEWAL_LETTER", "km")
    assert last["font_digest"] and (await registrar.post("/template-reviews/release-check", body))["released"]


async def test_a_missing_letter_or_an_overflow_rejects_the_proof(people):
    from datetime import datetime, timezone

    def page(kind, name, lang="km", **words):
        return layouts.draw(kind, "A", layouts.Words(lang, words), layouts.sample(kind, name, "Stall 007, Phnom Penh"), office="ICT BMC", heading=True, paper="A4", reference="test", created=datetime(2027, 1, 1, tzinfo=timezone.utc))[1]

    assert any("No glyph" in f for f in page("LICENCE_LETTER", "名前"))
    assert any("there is room for" in f for f in page("LICENCE_LETTER", "Very long name " * 60))
    assert any("No text for" in f for f in page("LICENCE_LETTER", "Keo Vichea", "fr"))
    for kind in layouts.FORMS:
        for lang in ("km", "en"):
            assert page(kind, "Keo Vichea", lang) == []

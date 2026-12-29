"""Fictional records for a test system (SRS Appendix I): one authority with something on every page. Runs once, only with demo logins."""
import hashlib
import io
import json
import uuid
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import func, select

from app.core import tenancy
from app.core.security import data_cipher, match_key, number_hint
from app.models.auth import Tenant, User
from app.models.base import utc_now
from app.models.geography import Commune, District, GeoChange, Province, Village
from app.models.jurisdiction import CasePolicy, Jurisdiction, LicenceClass, PolicyVersion, Territory
from app.models.languages import CurrencyRule, FormatProfile, LocalePack, NameForm, TemplateReview
from app.models.licensing import (
    Address, Alias, Application, Assignment, Company, Correction, Customer, Decision, DuplicateCase, Eligibility, Evidence, Finding, Identity, Letter, LetterSnapshot, NumberSeries, OperationYear, Recommendation, Renewal,
    RenewalDiff, Replacement, Requirement, SiteAddress, SiteChange, SiteCheck, Store, Submission, Succession, Template, Void, YearLink,
)
from app.models.migration import Batch, Crosswalk, MigrationException, Reconciliation, SourceRow
from app.models.operations import FederatedIdentity, IdentityProvider, IncidentRecord, ProvisioningEvent, RecoveryRun, ServiceSite
from app.models.oversight import AccessReview, Disposal, Hold, RetentionRule
from app.models.printing import Certificate, PrintJob, Receipt, Reprint
from app.models.privacy import DataPolicy, Disclosure, DocumentAmendment, ErasureJob, PrivacyCase, ResidencyRule
from app.models.reporting import Export, Period, ReportRun
from app.resources import documents as printing, languages, reporting
from app.resources.geography import path_of
from app.resources.intake import seal
from app.services import attachments
from app.services.storage_service import store_object
from app.resources.letters import USUAL
from app.services.common import emit_event
from app.services.documents import font_digest
from app.services.engine import Ctx
from app.services.policy import format_civil

PLACES = [("001", "ភ្នំពេញ", "Phnom Penh", [
    ("0101", "ចំការមន", "Chamkar Mon", [("010101", "ទន្លេបាសាក់", "Tonle Basak", [("01010101", "ភូមិ ១", "Phum 1"), ("01010102", "ភូមិ ២", "Phum 2")]), ("010102", "បឹងកេងកងទី១", "Boeng Keng Kang Ti Muoy", [("01010201", "ភូមិ ១", "Phum 1")])]),
    ("0102", "ដូនពេញ", "Doun Penh", [("010201", "ផ្សារថ្មីទី១", "Phsar Thmei Ti Muoy", [("01020101", "ភូមិ ៤", "Phum 4")]), ("010202", "វត្តភ្នំ", "Voat Phnum", [("01020201", "ភូមិ ២", "Phum 2")])])]),
    ("002", "បន្ទាយមានជ័យ", "Banteay Meanchey", [("0201", "ប៉ោយប៉ែត", "Paoy Paet", [("020101", "ប៉ោយប៉ែត", "Paoy Paet", [("02010101", "ក្បាលស្ពាន", "Kbal Spean")])])])]
LONG_NAME = "លោកស្រី កែវ វិជ្ជា សុវណ្ណារ៉ា Keo Vichea Sovannara"
KHMER = str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")
ITEMS = {"IDENTITY": ("Identity card of the applicant", "អត្តសញ្ញាណប័ណ្ណរបស់អ្នកស្នើសុំ"), "PREMISES": ("Lease or title of the premises", "កិច្ចសន្យាជួល ឬប័ណ្ណកម្មសិទ្ធិទីតាំង"),
         "PRIOR_LETTER": ("Licence letter of the year before", "លិខិតអាជ្ញាបណ្ណឆ្នាំមុន"), "TAX_CERTIFICATE": ("Tax registration certificate", "វិញ្ញាបនបត្រចុះបញ្ជីពន្ធដារ")}
LONG_ADDRESS = "តូបលេខ ០០៧ ផ្ទះលេខ ១២៨ ផ្លូវលេខ ២៧១ ក្រុម ១២ ភូមិ ៤ សង្កាត់ផ្សារថ្មីទី១ ខណ្ឌដូនពេញ រាជធានីភ្នំពេញ ព្រះរាជាណាចក្រកម្ពុជា"


def sample_page(words: str) -> bytes:
    page, out = Image.new("RGB", (900, 560), "white"), io.BytesIO()
    ImageDraw.Draw(page).multiline_text((60, 60), f"SAMPLE DOCUMENT\n\n{words}\n\nMade by the program for training.", fill="black", font=ImageFont.load_default(36))
    page.save(out, "PNG")
    return out.getvalue()


async def seed_demo_data(tenant_id: uuid.UUID) -> None:
    async with tenancy.tenant_session(tenant_id) as db:
        if await db.scalar(select(func.count(Jurisdiction.id))):
            return
        now, today = utc_now(), date.today()
        people = {u.username: u.id for u in (await db.execute(select(User))).scalars()}
        db.add(Tenant(office_code="PILOT-B", office_name="Pilot authority B", state="DRAFT", created_by=people["admin"]))

        zone = ZoneInfo("Asia/Phnom_Penh")
        # The samples of papers and months come from the same functions that people use
        ctx = Ctx(db, SimpleNamespace(tenant=await db.get(Tenant, tenant_id), id=people["registrar"], username="registrar", zone=zone, today=lambda: now.astimezone(zone).date(), region=lambda *_: None), None)

        async def add(*rows):
            db.add_all(rows)
            await db.flush()
            return rows[0] if len(rows) == 1 else rows

        # ── Policies and places
        office = await add(Jurisdiction(country_code="KH", office_ref="Phnom Penh licensing office", time_zone="Asia/Phnom_Penh", official_languages=["km", "en"], weekend_days=[5, 6],
                                        holidays=["2027-01-01", "2027-01-07", "2027-03-08", "2027-04-14", "2027-04-15", "2027-04-16", "2027-05-01"], privacy_response_days=3, state="ACTIVE", created_by=people["policy"]))
        year = today.year
        first = await add(PolicyVersion(jurisdiction_id=office.id, licence_scope="MONEY_CHANGER", version_no=1, effective_at=datetime(year - 1, 1, 1, tzinfo=timezone.utc) - timedelta(hours=7), ends_at=None, transition_rule="PRESERVE",
                                        evidence_ref="Legal review 1", approver_id=people["approver"], created_by_user=people["policy"], created_by=people["policy"], state="RATIFIED"))
        draft = await add(PolicyVersion(jurisdiction_id=office.id, licence_scope="MONEY_CHANGER", version_no=2, effective_at=datetime(year + 1, 7, 1, tzinfo=timezone.utc) - timedelta(hours=7), ends_at=None, transition_rule="RECHECK",
                                        evidence_ref="Legal review 2", created_by_user=people["policy"], created_by=people["policy"], state="DRAFT"))
        standard = await add(LicenceClass(policy_version_id=first.id, class_code="STANDARD", activity_codes=["CASH_EXCHANGE"], valid_months=12, renewal_days=31, document_set=["IDENTITY", "PREMISES"], state="VALIDATED"))
        await add(LicenceClass(policy_version_id=draft.id, class_code="STANDARD", activity_codes=["CASH_EXCHANGE"], valid_months=12, renewal_days=31, document_set=["IDENTITY", "PREMISES", "TAX_CERTIFICATE"], state="VALIDATED"))
        nodes, villages = {}, {}

        async def node(code, km, en, parent, level):
            nodes[code] = await add(Territory(jurisdiction_id=office.id, parent_id=nodes[parent].id if parent else None, local_code=code, level_no=level, localized_labels={"km": km, "en": en}, reporting_level=level == 2, state="RESOLVED"))
            return nodes[code].id

        for p, p_km, p_en, districts in PLACES:
            province = await add(Province(branch_code=p, name_kh=p_km, name_en=p_en, territory_id=await node(p, p_km, p_en, None, 1), state="PUBLISHED", created_by=people["registrar"]))
            for d, d_km, d_en, communes in districts:
                district = await add(District(province_id=province.id, district_code=d, name_kh=d_km, name_en=d_en, territory_id=await node(d, d_km, d_en, p, 2), state="VALIDATED"))
                for c, c_km, c_en, items in communes:
                    commune = await add(Commune(district_id=district.id, commune_code=c, name_kh=c_km, name_en=c_en, territory_id=await node(c, c_km, c_en, d, 3), state="VERIFIED"))
                    for v, v_km, v_en in items:
                        villages[v] = await add(Village(commune_id=commune.id, village_code=v, name_kh=v_km, name_en=v_en, territory_id=await node(v, v_km, v_en, c, 4), state="RESOLVED"))
        await add(Village(commune_id=villages["01020201"].commune_id, village_code="01020202", name_kh="ភូមិ ៣", name_en="Phum 3", state="DRAFT"))
        await add(GeoChange(village_id=villages["02010101"].id, effective_on=today, reason="Decision of the province", new_name_kh="ក្បាលស្ពាន ១", new_name_en="Kbal Spean 1", state="DRAFT", created_by=people["registrar"]))

        # ── Languages
        packs = {}
        for tag, direction, fallback, texts in (("en", "ltr", None, {}), ("km", "ltr", "en", {}), ("ar", "rtl", "en", {"Sign out": "تسجيل الخروج", "Settings": "الإعدادات", "Dashboard": "لوحة المعلومات"})):
            packs[tag] = await add(LocalePack(jurisdiction_id=office.id, language_tag=tag, direction=direction, revision_no=1, fallback_tag=fallback, strings=texts, state="PUBLISHED" if tag != "ar" else "DRAFT", created_by=people["language"]))
        await add(FormatProfile(jurisdiction_id=office.id, language_tag="km", calendar_code="gregorian", date_pattern="ថ្ងៃទី dd ខែ MMMM ឆ្នាំ yyyy", numbering_system="khmr", first_weekday="monday", state="PREVIEWED"),
                  FormatProfile(jurisdiction_id=office.id, language_tag="en", calendar_code="gregorian", date_pattern="d MMMM yyyy", numbering_system="latn", first_weekday="monday", state="DRAFT"))
        start = datetime(year, 1, 1, tzinfo=timezone.utc)
        await add(CurrencyRule(jurisdiction_id=office.id, currency_code="USD", fraction_digits=2, rounding_mode="HALF_UP", effective_at=start, state="VALIDATED"),
                  CurrencyRule(jurisdiction_id=office.id, currency_code="KHR", fraction_digits=0, rounding_mode="HALF_UP", effective_at=start, state="VALIDATED"))
        templates = {(t.form_kind, t.locale): t for t in (await db.execute(select(Template))).scalars()}
        for lang in ("km", "en"):       # these two wait for their proof, so that the way to a published template can be tried
            await add(TemplateReview(template_id=templates[("RENEWAL_LETTER", lang)].id, locale_pack_id=packs[lang].id, longest_name=LONG_NAME, longest_address=LONG_ADDRESS, findings=[], state="DRAFT", created_by=people["language"]))
        for kind in ("LICENCE_LETTER", "NEW_REQUEST", "ACKNOWLEDGEMENT"):
            for lang in ("km", "en"):
                proof = await add(TemplateReview(template_id=templates[(kind, lang)].id, locale_pack_id=packs[lang].id, longest_name=LONG_NAME, longest_address=LONG_ADDRESS, findings=[], state="DRAFT", created_by=people["language"], reviewer_id=people["registrar"], decided_by=people["registrar"], decided_at=now))
                data, proof.findings = await languages.render_proof(ctx, proof)
                proof.font_digest, proof.proof_ref, proof.state, templates[(kind, lang)].state = font_digest(), attachments.digest(data), "SIGNED", "PUBLISHED"

        # ── Applicants, a letter and a waiting case
        this_year = await add(OperationYear(jurisdiction_id=office.id, year_value=str(year), opens_on=date(year, 1, 1), closes_on=date(year, 12, 31), state="OPEN", created_by=people["intake"]))
        next_year = await add(OperationYear(jurisdiction_id=office.id, year_value=str(year + 1), opens_on=min(date(year, 10, 1), today - timedelta(days=30)), closes_on=date(year + 1, 3, 31), state="OPEN", created_by=people["intake"]))
        old_year = await add(OperationYear(jurisdiction_id=office.id, year_value=str(year - 2), opens_on=date(year - 2, 1, 1), closes_on=date(year - 2, 12, 31), state="CLOSED"))
        last_year = await add(OperationYear(jurisdiction_id=office.id, year_value=str(year - 1), opens_on=date(year - 1, 1, 1), closes_on=date(year - 1, 12, 31), state="CLOSED"))
        await add(NumberSeries(jurisdiction_id=office.id, operation_year_id=next_year.id, prefix="", last_value=0, state="OPEN", created_by=people["approver"]))
        series = await add(NumberSeries(jurisdiction_id=office.id, operation_year_id=this_year.id, prefix="", last_value=114, state="OPEN"))

        clerk = people["intake"]

        async def holder(family_km, given_km, family_en, given_en, shop, stall, village, line_en, line_km, phone="012 345 678", number=None):
            customer = await add(Customer(family_kh=family_km, given_kh=given_km, family_en=family_en, given_en=given_en, dob=date(1990, 6, 15), gender="FEMALE", nationality="Cambodian", phone=phone, state="CHECKED", created_by=clerk))
            number = number or f"0{uuid.uuid4().int % 10**8:08d}"
            await add(Identity(customer_id=customer.id, nid_ciphertext=data_cipher().encrypt(number.encode()).decode(), nid_match_key=match_key(str(tenant_id), number), nid_hint=number_hint(number), state="MATCHED", created_by=clerk),
                      Address(customer_id=customer.id, village_id=villages[village].id, territory_id=villages[village].territory_id, address_kind="CURRENT", house_no="128", street_no="271", source_path={}, state="CONFIRMED", created_by=clerk),
                      Address(customer_id=customer.id, village_id=villages["02010101"].id, territory_id=villages["02010101"].territory_id, address_kind="BIRTH", source_path={}, state="CONFIRMED", created_by=clerk))
            company = await add(Company(customer_id=customer.id, trading_name=shop, state="VERIFIED", created_by=clerk))
            store = await add(Store(company_id=company.id, village_id=villages[village].id, territory_id=villages[village].territory_id, store_no_en=stall, store_no_kh=stall.translate(KHMER), local_numbers={"en": stall, "km": stall.translate(KHMER)}, state="CHECKED", created_by=clerk))
            await add(SiteAddress(store_id=store.id, line_en=line_en, line_kh=line_km, state="CONFIRMED", created_by=clerk), SiteCheck(store_id=store.id, outcome="PASSED", checked_on=today - timedelta(days=20), state="COMPLETED", created_by=clerk))
            return customer, store

        keo, lotus = await holder("កែវ", "វិជ្ជា", "Keo", "Vichea", "Lotus  Exchange", "007", "01020101", "Stall 007, No. 128, Street 271, Phnom Penh", "តូបលេខ ០០៧ ផ្ទះលេខ ១២៨ ផ្លូវ ២៧១ រាជធានីភ្នំពេញ")
        former, closed = await holder("លី", "សុផល", "Ly", "Sophal", "Riverside Exchange", "021", "01010101", "Stall 021, Sisowath Quay, Phnom Penh", "តូបលេខ ០២១ មាត់ទន្លេ រាជធានីភ្នំពេញ", phone="015 222 333")

        golden, star = await holder("ចាន់", "ដារ៉ា", "Chan", "Dara", "Golden Star Exchange", "015", "01020101", "Stall 015, Street 271, Phnom Penh", "តូបលេខ ០១៥ ផ្លូវ ២៧១ រាជធានីភ្នំពេញ", phone="016 111 222")
        lim, mekong = await holder("លឹម", "ស្រីនាង", "Lim", "Sreyneang", "Mekong Exchange", "018", "01020201", "Stall 018, Street 102, Phnom Penh", "តូបលេខ ០១៨ ផ្លូវ ១០២ រាជធានីភ្នំពេញ", phone="017 333 444")
        heng, central = await holder("ហេង", "សុខា", "Heng", "Sokha", "Central Market Exchange", "042", "01020101", "Stall 042, Central Market, Phnom Penh", "តូបលេខ ០៤២ ផ្សារថ្មី រាជធានីភ្នំពេញ", phone="011 555 666")
        shops = {lotus.id: "Lotus  Exchange", closed.id: "Riverside Exchange", star.id: "Golden Star Exchange", mekong.id: "Mekong Exchange", central.id: "Central Market Exchange"}

        async def premises(store):
            line = (await db.execute(select(SiteAddress).where(SiteAddress.store_id == store.id, SiteAddress.state == "CONFIRMED"))).scalar_one()
            return {"trading_name": shops[store.id], "store": str(store.id), "stall_numbers": store.local_numbers, "location_version": 1, "path": await path_of(ctx, await db.get(Village, store.village_id)), "address_line_en": line.line_en, "address_line_kh": line.line_kh}

        async def letter(number, customer, store, period, issued, state="ISSUED", **more):
            place = await premises(store)
            row = await add(Letter(**{"letter_no": number, "customer_id": customer.id, "store_id": store.id, "operation_year_id": period.id, "series_id": series.id if period is this_year else None, "issued_at": issued, "civil_date": issued.date(), "state": state,
                                      "date_en": format_civil(issued.date(), USUAL["en"]), "date_kh": format_civil(issued.date(), USUAL["km"]), "description_en": place["address_line_en"], "description_kh": place["address_line_kh"], **more}))
            sealed = {"letter_no": number, "licence_year": period.year_value, "civil_date": str(row.civil_date), "date_en": row.date_en, "date_kh": row.date_kh, "applicant": {"reference": str(customer.id), "name_en": f"{customer.family_en} {customer.given_en}", "name_kh": f"{customer.family_kh} {customer.given_kh}"},
                      "premises": place, "description_en": row.description_en, "description_kh": row.description_kh}
            return row, await add(LetterSnapshot(letter_id=row.id, payload_json=sealed, digest=seal(sealed), state="SEALED"))

        letter_114, sealed_114 = await letter("114", keo, lotus, this_year, now - timedelta(days=60), description_en="Stall 007, No. 126, Street 271, Phnom Penh", description_kh="តូបលេខ ០០៧ ផ្ទះលេខ ១២៦ ផ្លូវ ២៧១ រាជធានីភ្នំពេញ")
        letter_114.application_id = (await add(Application(customer_id=keo.id, store_id=lotus.id, operation_year_id=this_year.id, request_kind="NEW", submitted_at=now - timedelta(days=75), state="ISSUED", created_by=clerk))).id
        letter_31, sealed_31 = await letter("31", former, closed, old_year, now - timedelta(days=900))
        case = await add(Application(customer_id=keo.id, store_id=lotus.id, operation_year_id=next_year.id, request_kind="RENEWAL", submitted_at=now - timedelta(days=2), state="SUBMITTED"))
        waiting = await add(Application(customer_id=former.id, store_id=closed.id, operation_year_id=next_year.id, request_kind="NEW", submitted_at=now - timedelta(days=1), state="SUBMITTED"))
        to_decide = await add(Application(customer_id=golden.id, store_id=star.id, operation_year_id=next_year.id, request_kind="NEW", submitted_at=now - timedelta(days=6), state="REVIEWED", created_by=clerk))
        to_issue = await add(Application(customer_id=lim.id, store_id=mekong.id, operation_year_id=next_year.id, request_kind="NEW", submitted_at=now - timedelta(days=9), state="APPROVED", created_by=clerk))
        finished = await add(Application(customer_id=heng.id, store_id=central.id, operation_year_id=this_year.id, request_kind="RENEWAL", submitted_at=now - timedelta(days=100), state="ISSUED", checklist_version=1, created_by=clerk))

        async def sample(application, position, words, scan_result, state):
            """A drawn page that says it is a sample."""
            data, key = sample_page(words), attachments.new_key(tenant_id, "png")
            storage = await store_object(key, data, "image/png")
            return await add(Evidence(application_id=application.id, requirement_id=position.id, object_key=key, digest=attachments.digest(data), file_name=f"sample-{position.item_code.lower()}.png", content_type="image/png",
                                      size_bytes=len(data), storage=storage, scan_result=scan_result, state=state, created_by=clerk))

        revisions = {}
        # ── Intake: checklists, a case in preparation, a suspected duplicate, a relocation
        items = {}
        for kind, codes in (("NEW", ("IDENTITY", "PREMISES")), ("RENEWAL", ("IDENTITY", "PREMISES", "PRIOR_LETTER"))):
            for code in codes:
                items[kind, code] = await add(Requirement(operation_year_id=next_year.id, request_kind=kind, item_code=code, name_en=ITEMS[code][0], name_kh=ITEMS[code][1], mandatory=True, from_version=1, state="PUBLISHED", created_by=clerk))
        await add(Requirement(operation_year_id=next_year.id, request_kind="NEW", item_code="TAX_CERTIFICATE", name_en=ITEMS["TAX_CERTIFICATE"][0], name_kh=ITEMS["TAX_CERTIFICATE"][1], mandatory=False, state="DRAFT", created_by=clerk))
        for application, person, store, period in ((case, keo, lotus, next_year), (waiting, former, closed, next_year), (to_decide, golden, star, next_year), (to_issue, lim, mekong, next_year), (finished, heng, central, this_year)):
            application.checklist_version = 1
            content = {"request": {"kind": application.request_kind, "licence_year": period.year_value, "checklist_version": 1},
                       "applicant": {"reference": str(person.id), "family_kh": person.family_kh, "given_kh": person.given_kh, "family_en": person.family_en, "given_en": person.given_en, "dob": str(person.dob)},
                       "premises": await premises(store), "evidence": []}
            for code in ("IDENTITY", "PREMISES", "PRIOR_LETTER"):
                if period is next_year and (application.request_kind, code) in items:
                    file = await sample(application, items[application.request_kind, code], ITEMS[code][0], "CLEAN", "ACCEPTED")
                    content["evidence"].append({"position": code, "file": str(file.id), "digest": file.digest})
            revisions[application.id] = await add(Submission(application_id=application.id, revision_no=1, submitted_by="intake", payload=content, digest=seal(content), state="FROZEN", created_by=clerk, decided_by=clerk, decided_at=application.submitted_at))
        sok = await add(Customer(family_kh="សុខ", given_kh="មករា", family_en="Sok", given_en="Makara", dob=date(1985, 1, 20), gender="MALE", nationality="Cambodian", phone="012 345 678", state="DRAFT", created_by=clerk))
        await add(Alias(customer_id=sok.id, spelling="Sokh Makara", locale="en", state="INDEXED", created_by=clerk), Alias(customer_id=keo.id, spelling="Keo Vichear", locale="en", state="DRAFT", created_by=clerk))
        await add(DuplicateCase(customer_id=keo.id, other_ref=sok.id, reason="Both gave the same telephone number", state="DRAFT", created_by=clerk))
        shop = await add(Company(customer_id=sok.id, trading_name="Makara Money Changer", state="DRAFT", created_by=clerk))
        stall = await add(Store(company_id=shop.id, village_id=villages["01020201"].id, territory_id=villages["01020201"].territory_id, store_no_en="B-12", store_no_kh="ខ-១២", local_numbers={"en": "B-12", "km": "ខ-១២"}, state="DRAFT", created_by=clerk))
        await add(SiteAddress(store_id=stall.id, line_en="Stall B-12, Phnom Penh", state="DRAFT", created_by=clerk), SiteCheck(store_id=stall.id, outcome="CONDITIONS", checked_on=today, notes="The price board is missing", state="DRAFT", created_by=clerk))
        await add(SiteChange(store_id=closed.id, effective_on=today, reason="The market is being rebuilt", new_village_id=villages["01020101"].id, new_store_no_en="033", new_store_no_kh="០៣៣", state="DRAFT", created_by=clerk))
        draft = await add(Application(customer_id=sok.id, store_id=stall.id, operation_year_id=next_year.id, request_kind="NEW", state="DRAFT", created_by=clerk))
        await sample(draft, items["NEW", "IDENTITY"], ITEMS["IDENTITY"][0], "NOT_SCANNED", "DRAFT")      # the scanner looks at it in the next minutes
        await add(CasePolicy(application_id=case.id, licence_class_id=standard.id, policy_version_id=first.id, submitted_policy_ref=first.id, review_items=[], state="BOUND"))
        for application in (to_decide, to_issue, finished):
            await add(CasePolicy(application_id=application.id, licence_class_id=standard.id, policy_version_id=first.id, submitted_policy_ref=first.id, review_items=[], state="BOUND", created_by=clerk))

        # ── Review: one case to claim, one at work, one to decide, one to issue
        reviewer, approver = people["reviewer"], people["approver"]

        async def reviewed(application, days, decided):
            """The way of an application up to the decision, or to the desk of the approver."""
            task = await add(Assignment(submission_id=revisions[application.id].id, user_id=reviewer, due_on=today + timedelta(days=14 - days), state="COMPLETED", created_by=clerk))
            advice = await add(Recommendation(assignment_id=task.id, outcome="APPROVE", rationale="All documents are there and the premises were inspected.", revision_digest=revisions[application.id].digest, state="FORWARDED", created_by=reviewer, decided_by=reviewer, decided_at=now - timedelta(days=days)))
            return await add(Decision(recommendation_id=advice.id, created_by=reviewer, **({"user_id": approver, "outcome": "APPROVED", "state": "APPROVED", "decided_by": approver, "decided_at": now - timedelta(days=days - 1)} if decided else {})))

        await add(Assignment(submission_id=revisions[waiting.id].id, due_on=today + timedelta(days=13), created_by=clerk))
        task = await add(Assignment(submission_id=revisions[case.id].id, user_id=reviewer, due_on=today + timedelta(days=12), state="CLAIMED", created_by=clerk))
        defect = await add(Finding(assignment_id=task.id, item_code="PREMISES", severity="MINOR", note="The house number on the lease is 126, in the application it is 128.", state="RAISED", created_by=reviewer))
        await add(Correction(finding_id=defect.id, response="The applicant shows the new lease with number 128.", state="DRAFT", created_by=reviewer))
        await add(Recommendation(assignment_id=task.id, outcome="APPROVE", rationale="The same owner and store as last year.", state="DRAFT", created_by=reviewer))
        await reviewed(to_decide, 2, False)
        approval = await reviewed(to_issue, 3, True)
        place = await premises(mekong)
        await add(Letter(letter_no="", decision_id=approval.id, application_id=to_issue.id, customer_id=lim.id, store_id=mekong.id, operation_year_id=next_year.id, description_en=place["address_line_en"], description_kh=place["address_line_kh"], state="PENDING"))

        # ── Letters: one replaced after a misprint, one voided
        earlier = await reviewed(finished, 90, True)
        letter_58, _ = await letter("58", heng, central, last_year, now - timedelta(days=430), "SUPERSEDED")
        misprint, _ = await letter("109", heng, central, this_year, now - timedelta(days=88), "SUPERSEDED", decision_id=earlier.id, application_id=finished.id)
        letter_110, _ = await letter("110", heng, central, this_year, now - timedelta(days=87), decision_id=earlier.id, application_id=finished.id)
        await add(Replacement(letter_id=misprint.id, successor_ref=letter_110.id, reason="The stall number was printed wrong", state="LINKED", created_by=approver, decided_by=approver, decided_at=now - timedelta(days=87)))
        cancelled, _ = await letter("112", lim, mekong, this_year, now - timedelta(days=70), "VOIDED")
        cancelled.application_id = (await add(Application(customer_id=lim.id, store_id=mekong.id, operation_year_id=this_year.id, request_kind="NEW", submitted_at=now - timedelta(days=80), state="ISSUED", created_by=clerk))).id
        await add(Void(letter_id=cancelled.id, reason="Printed twice by mistake", authorized_by="Director, order 7", state="CONFIRMED", created_by=approver, decided_by=approver, decided_at=now - timedelta(days=69)))

        # ── Renewals: one finished, one under review, one to link
        done = await add(Renewal(application_id=finished.id, letter_id=letter_58.id, old_letter_no="58", state="COMPLETED", created_by=clerk))
        running = await add(Renewal(application_id=case.id, letter_id=letter_114.id, old_letter_no="114", state="SUBMITTED", created_by=clerk))
        for renewal, before, target in ((done, last_year, this_year), (running, this_year, next_year)):
            await add(Eligibility(renewal_id=renewal.id, result="ELIGIBLE", differences=[], checked_at=now - timedelta(days=2), state="CHECKED", created_by=clerk), YearLink(renewal_id=renewal.id, operation_year_id=target.id, previous_year=before.year_value, state="VALIDATED", created_by=clerk))
        place = await premises(lotus)
        await add(RenewalDiff(renewal_id=running.id, field_name="description_en", prior_value=letter_114.description_en, proposed_value=place["address_line_en"], state="ACKNOWLEDGED", created_by=clerk),
                  RenewalDiff(renewal_id=running.id, field_name="description_kh", prior_value=letter_114.description_kh, proposed_value=place["address_line_kh"], state="ACKNOWLEDGED", created_by=clerk))
        await add(Succession(renewal_id=done.id, letter_id=letter_110.id, effective_on=letter_110.civil_date, state="COMPLETED", created_by=clerk))
        coming = await add(Application(customer_id=heng.id, store_id=central.id, operation_year_id=next_year.id, request_kind="RENEWAL", state="DRAFT", created_by=clerk))
        await add(Renewal(application_id=coming.id, old_letter_no="110", state="DRAFT", created_by=clerk))
        await add(CasePolicy(application_id=waiting.id, licence_class_id=standard.id, review_items=[], state="DRAFT"))
        await add(NameForm(customer_id=keo.id, language_tag="km", display_name="កែវ វិជ្ជា", script_code="Khmr", verified_by="intake", evidence_ref="Identity card", search_aliases=["កែវ វិជា"], state="VERIFIED"),
                  NameForm(customer_id=keo.id, language_tag="en", display_name="Keo Vichea", script_code="Latn", evidence_ref="Passport", search_aliases=["Keo Vichear"], state="DRAFT"))

        # ── Papers: an original with a request for a copy, one to print, a request form and two receipts
        registrar, papers = people["registrar"], {}
        for lang in ("km", "en"):
            papers[lang] = await add(Certificate(letter_id=letter_114.id, template_id=templates[("LICENCE_LETTER", lang)].id, created_by=registrar, decided_by=registrar, decided_at=now))
            await printing._render(ctx, papers[lang], {})
        first_print = await add(PrintJob(certificate_id=papers["km"].id, template_id=papers["km"].template_id, copies=2, created_by=registrar))
        await printing._release(ctx, first_print, {})
        first_print.printed_at, first_print.state = now - timedelta(days=59), "PRINTED"
        await add(Reprint(print_job_id=first_print.id, reason="The holder lost the letter during a move", requested_by="registrar", copies=1, created_by=registrar), PrintJob(certificate_id=papers["en"].id, template_id=papers["en"].template_id, copies=1, created_by=registrar),
                  PrintJob(submission_id=revisions[waiting.id].id, template_id=templates[("NEW_REQUEST", "km")].id, copies=1, created_by=registrar))
        receipt = await add(Receipt(application_id=waiting.id, receipt_kind="ACKNOWLEDGEMENT", created_by=registrar, decided_by=registrar, decided_at=now - timedelta(days=1)))
        await printing._record(ctx, receipt, {})
        await add(Receipt(application_id=case.id, receipt_kind="ACKNOWLEDGEMENT", created_by=registrar))

        # ── Months: the ones before are closed, this one is open
        analyst, months = people["analyst"], sorted({(now - timedelta(days=d)).astimezone(ctx.me.zone).date().replace(day=1) for d in range(89)})
        for first_day in months:
            month = await add(Period(starts_on=first_day, ends_on=reporting.next_month(first_day), summary={}, created_by=analyst))
            month.summary = await reporting._fill(ctx, month)
            if first_day != months[-1]:
                month.state, month.decided_by, month.decided_at = "CLOSED", analyst, now
                run = await add(ReportRun(period_id=month.id, jurisdiction_id=office.id, zone_id=ctx.me.zone.key, as_of=now, filter_json={"month": f"{first_day:%Y-%m}", "district": None, "request_kind": None}, result={}, created_by=analyst, decided_by=analyst, decided_at=now))
                await reporting._freeze(ctx, run, {})
        await add(ReportRun(period_id=month.id, request_kind="RENEWAL", zone_id=ctx.me.zone.key, as_of=now, filter_json={"month": f"{first_day:%Y-%m}", "district": None, "request_kind": "RENEWAL"}, result={}, created_by=analyst),
                  Export(report_run_id=run.id, content="DISTRICT_TOTALS", file_format="xlsx", purpose="Monthly letter to the ministry", valid_until=now - timedelta(days=2), removed_at=now - timedelta(days=2), state="EXPIRED", created_by=analyst))

        # ── Oversight
        rule = await add(RetentionRule(record_kind="LETTER_SNAPSHOT", duration_days=730, basis_ref="Archive decision 12", state="PUBLISHED", created_by=people["auditor"]))
        await add(RetentionRule(record_kind="SOURCE_ROW", duration_days=None, basis_ref=None, state="DRAFT", created_by=people["auditor"]))
        await add(Hold(letter_id=letter_114.id, reason="Question of the inspectorate", starts_on=today - timedelta(days=10), state="PLACED", created_by=people["auditor"]))
        await add(Disposal(retention_rule_id=rule.id, object_ref=f"letter_snapshots:{sealed_31.id}", state="SCHEDULED"))
        await add(AccessReview(user_id=people["reviewer"], findings=[], state="DRAFT", created_by=people["auditor"]))

        # ── Privacy
        everybody = ["INTAKE_CLERK", "REVIEWER", "APPROVER"]
        await add(DataPolicy(jurisdiction_id=office.id, purpose_code="LICENSING", field_scope=["dob", "family_en", "family_kh", "gender", "given_en", "given_kh", "nationality", "phone"], required_fields=["family_kh", "given_kh"], allowed_roles=everybody,
                             retention_trigger="LICENCE_END", duration_days=1825, basis_ref="Licensing decree, article 7", state="PUBLISHED", created_by=people["privacy"]),
                  DataPolicy(jurisdiction_id=office.id, purpose_code="STATISTICS", field_scope=["gender"], required_fields=[], allowed_roles=["ANALYST"], retention_trigger="COLLECTED", duration_days=365, basis_ref="", state="DRAFT", created_by=people["privacy"]))
        regions = {}
        for dataset in ("primary", "objects", "logs", "queues", "backups"):
            regions[dataset] = await add(ResidencyRule(jurisdiction_id=office.id, dataset_type=dataset, allowed_regions=["KH-PNH", "KH-SHV"], provider_ref="Own data centre", effective_at=start, state="ENFORCED", created_by=people["privacy"]))
        access = await add(PrivacyCase(customer_id=keo.id, jurisdiction_id=office.id, request_type="ACCESS", received_at=now - timedelta(days=1), deadline_at=now + timedelta(days=4), verified_at=now - timedelta(hours=20), requester_evidence="Identity card shown at the counter",
                                       decision_ref="PD-2", reviewer_ref=people["privacy"], withheld=[], state="DECIDED", created_by=people["privacy"]))
        await add(PrivacyCase(customer_id=former.id, jurisdiction_id=office.id, request_type="CORRECTION", received_at=now, deadline_at=now + timedelta(days=5), reviewer_ref=people["privacy"], withheld=[], state="RECEIVED", created_by=people["privacy"]))
        erasure = await add(PrivacyCase(customer_id=former.id, jurisdiction_id=office.id, request_type="ERASURE", received_at=now - timedelta(days=1), deadline_at=now + timedelta(days=4), verified_at=now - timedelta(hours=20), requester_evidence="Notarised letter",
                                        decision_ref="PD-3", reviewer_ref=people["privacy"], withheld=[], state="DECIDED", created_by=people["privacy"]))
        fixed = await add(PrivacyCase(customer_id=keo.id, jurisdiction_id=office.id, request_type="CORRECTION", received_at=now - timedelta(days=9), deadline_at=now - timedelta(days=4), verified_at=now - timedelta(days=8), requester_evidence="Passport",
                                      decision_ref="PD-1", reviewer_ref=people["privacy"], withheld=[], state="CLOSED", created_by=people["privacy"]))
        await add(DocumentAmendment(privacy_case_id=fixed.id, letter_snapshot_id=sealed_114.id, original_digest=sealed_114.digest, correction="Keo Vichea", state="RECORDED"))
        await add(Disclosure(privacy_case_id=access.id, purpose_code="LICENSING", recipient_ref="Applicant, at the counter", manifest={"fields": ["family_en", "given_en", "phone"], "withheld": [{"field": "witness_name", "reason": "OTHER_PERSON"}]},
                             manifest_digest=hashlib.sha256(b"demo").hexdigest(), state="DRAFT", created_by=people["privacy"]))
        await add(ErasureJob(privacy_case_id=erasure.id, scheduled_at=now, object_refs=[f"customers:{former.id}"], manifest=[], state="DRAFT", created_by=people["privacy"]))

        # ── Operations
        provider = await add(IdentityProvider(issuer="https://identity.example.org", client_ref="mbl-back-office", allowed_groups=["licensing"], state="DRAFT", created_by=people["operations"]))
        await add(FederatedIdentity(identity_provider_id=provider.id, subject_ref="staff-0042", user_id=people["analyst"], last_event_seq=40, state="ACTIVE"))
        await add(ProvisioningEvent(identity_provider_id=provider.id, subject_ref="staff-0042", user_id=people["analyst"], change_kind="GRANT", external_ref="evt-41", event_seq=41, received_at=now, state="DRAFT", created_by=people["operations"]))
        await add(IncidentRecord(title="Backup copy delayed", severity="MEDIUM", detected_at=now - timedelta(hours=3), owner_ref="operations", review_due_at=now + timedelta(days=3), response_log=[{"at": now.isoformat(), "by": "operations", "what": "RECORDED"}], state="DRAFT", created_by=people["operations"]))
        site = await add(ServiceSite(region_code="KH-PNH", site_role="PRIMARY", residency_rule_id=regions["primary"].id, health_at=now, fence_epoch=1, writer_lease_until=now + timedelta(minutes=15), state="ACTIVE", created_by=people["operations"]))
        await add(ServiceSite(region_code="KH-SHV", site_role="STANDBY", residency_rule_id=regions["primary"].id, health_at=now, fence_epoch=0, state="ACTIVE", created_by=people["operations"]))
        await add(RecoveryRun(service_site_id=site.id, started_at=now - timedelta(days=20), restored_at=now - timedelta(days=20) + timedelta(minutes=48), checkpoint_ref="Drill of last month", evidence_ref="Paper register", evidence=["events=0"], differences=[], state="RECONCILED",
                              created_by=people["operations"], decided_by=people["operations2"]))

        # ── Migration: synthetic rows, not the real Access file
        batch = await add(Batch(file_digest=hashlib.sha256(b"synthetic drill").hexdigest(), captured_at=now - timedelta(days=5), source_name="synthetic-drill.json", row_counts={"tbcustomers": 1, "tbletters": 2}, state="LOADED", created_by=people["migration"]))

        def source(table, key, data, kind, state):
            text = json.dumps(data, sort_keys=True, ensure_ascii=False)
            return SourceRow(batch_id=batch.id, table_name=table, source_key=key, row_digest=hashlib.sha256(text.encode()).hexdigest(), payload_encrypted=data_cipher().encrypt(text.encode()).decode(), classification=kind, inferred_approval=False, state=state)

        s1 = await add(source("tbcustomers", "4", {"cid": "4", "lastnameen": "Keo", "firstnameen": "Vichea"}, "APPLICANT", "LOADED"))
        s2 = await add(source("tbletters", "114", {"lid": "114", "cid": "4", "letterno": "114", "status": "0"}, "ZERO_STATUS", "LOADED"))
        s3 = await add(source("tbletters", "113", {"lid": "113", "cid": "999", "letterno": "113", "status": "0"}, "ZERO_STATUS", "HELD"))
        await add(Crosswalk(source_row_id=s1.id, target_table="customers", target_id=str(keo.id), state="BOUND"), Crosswalk(source_row_id=s2.id, target_table="letters", target_id=str(letter_114.id), state="BOUND"))
        await add(MigrationException(source_row_id=s3.id, reason="cid 999 is not in tbcustomers", state="DRAFT"))
        await add(Reconciliation(batch_id=batch.id, table_name="tbcustomers", staged_count=1, loaded_count=1, held_count=0, state="SIGNED"), Reconciliation(batch_id=batch.id, table_name="tbletters", staged_count=2, loaded_count=1, held_count=1, state="DRAFT"))

        await emit_event(db, "letters.issued", f"letters:{letter_114.id}", "approver", {"decision_by": "approver", "letter_no": "114"}, once=True)
        await emit_event(db, "demo_data.loaded", f"tenants:{tenant_id}")
        await db.commit()

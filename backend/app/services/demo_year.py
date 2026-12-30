"""Made-up records for a test system: two licence years of history and the desk work of today.

    python -m app.services.demo_year          shows what would be added, changes nothing
    python -m app.services.demo_year --load   adds it in one transaction, once for each database
    python -m app.services.demo_year --history 2024 2025 --province 21 --load
                                              only these licence years, only shops in one province (its branch code)

Every person, shop and paper is invented. The telephone numbers begin with 000, which nobody has. No message is sent.
Letters use numbers and months that are still free; records that are there already stay as they are."""
import argparse
import asyncio
import random
import uuid
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from sqlalchemy import func, select

from app.core import tenancy
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.security import data_cipher, match_key, number_hint
from app.models.auth import Tenant, User
from app.models.base import as_utc, utc_now
from app.models.geography import Commune, District, Province, Village
from app.models.jurisdiction import CasePolicy, Jurisdiction, LicenceClass, PolicyVersion
from app.models.licensing import (
    Address, Application, Assignment, Company, Customer, Decision, Eligibility, Evidence, Finding, Identity, Letter, LetterSnapshot, NumberSeries, OperationYear, Recommendation, Renewal, Replacement, Requirement, SiteAddress,
    SiteCheck, Store, Submission, Succession, Void, YearLink,
)
from app.models.migration import Crosswalk
from app.models.oversight import Event
from app.models.reporting import Period, ReportRun
from app.resources import geography, reporting
from app.resources.geography import path_of
from app.resources.intake import seal
from app.resources.letters import USUAL
from app.services import attachments
from app.services.common import emit_event
from app.services.demo_data import KHMER, sample_page
from app.services.engine import Ctx
from app.services.old_places import places_of
from app.services.policy import format_civil
from app.services.storage_service import store_object

ZONE = ZoneInfo("Asia/Phnom_Penh")
FAMILIES = [("សុខ", "Sok"), ("ចាន់", "Chan"), ("គឹម", "Kim"), ("លី", "Ly"), ("ហេង", "Heng"), ("ឈុន", "Chhun"), ("មាស", "Meas"), ("ប្រាក់", "Prak"), ("នួន", "Nuon"), ("ទេព", "Tep"), ("រស់", "Ros"), ("សេង", "Seng"),
            ("យឹម", "Yim"), ("ពៅ", "Pov"), ("ឈឹម", "Chhim"), ("ណុប", "Nop"), ("ខៀវ", "Khiev"), ("អ៊ុក", "Ouk"), ("សៅ", "Sao"), ("ផាន", "Phan")]
WOMEN = [("បុប្ផា", "Bopha"), ("ចន្ធូ", "Chanthou"), ("ស្រីមុំ", "Sreymom"), ("សុភា", "Sophea"), ("ចាន់ធី", "Chanthy"), ("កល្យាណ", "Kalyan"), ("ម៉ាលី", "Maly"), ("រតនា", "Ratana"), ("ស្រីល័ក្ខ", "Sreyleak"), ("វណ្ណា", "Vanna"), ("សុគន្ធា", "Sokunthea"), ("ធីតា", "Thida")]
MEN = [("សុវណ្ណ", "Sovann"), ("វិបុល", "Vibol"), ("ពិសិដ្ឋ", "Piseth"), ("រដ្ឋា", "Ratha"), ("ចំរើន", "Chamroeun"), ("សំណាង", "Samnang"), ("វុទ្ធី", "Vuthy"), ("សុភក្រ្ត", "Sopheak"), ("មករា", "Makara"), ("បូរី", "Borey")]
SHOPS = ["Romduol", "Apsara", "Golden Lotus", "Blue River", "Sunrise", "White Elephant", "Naga", "Jasmine", "Sugar Palm", "Silver Moon", "Kingfisher", "Green Field", "Lucky Star", "Red Stone", "New Bridge", "Rainbow"]
MORE_SHOPS = ["Angkor Star", "Bamboo", "Banyan", "Bright Day", "Champa", "Coconut Tree", "Dragonfly", "Eastern Gate", "Evergreen", "Fair Wind", "Firefly", "Five Stars", "Good Harvest", "Happy Market", "Heron", "Honey Bee", "Koh Snay", "Lakeside",
              "Mango Garden", "Morning Light", "Mountain View", "North Star", "Orchid", "Peacock", "Pearl", "Pine Tree", "Rice Field", "River Bank", "Rumdeng", "Silk Road", "Stone Bridge", "Sun and Moon", "Swallow", "Tamarind", "Three Rivers", "Tonle", "Turtle", "Water Lily", "West Wind", "Yellow Bird"]
PUBLIC_HOLIDAYS = [(1, 1), (1, 7), (3, 8), (4, 14), (4, 15), (4, 16), (5, 1), (5, 14), (6, 18), (9, 24), (10, 15), (11, 9)]      # those with a fixed day
FIRST_HISTORY, GROWTH = 100, 15         # letters of the first finished year, and how many more in each year after it
KINDS = ["Exchange", "Money Exchange", "Currency Exchange"]
MONTHS = {1: 14, 2: 11, 3: 9, 4: 4, 5: 6, 6: 6, 7: 6, 8: 6, 9: 5, 10: 6, 11: 5, 12: 5}       # most people renew at the start of the year
HISTORY = 80             # letters of the first year; the second one fills its free numbers
DESK = [("DRAFT", 5), ("SUBMITTED", 8), ("CLAIMED", 6), ("RETURNED", 3), ("REVIEWED", 6), ("APPROVED", 5), ("REFUSED", 2)]      # cases of the coming year
MARK = "demo_year.loaded"


class SampleYears:
    def __init__(self, db, ctx: Ctx, people: dict[str, uuid.UUID], office: Jurisdiction, licence: LicenceClass, places: list, save: bool):
        self.save = save
        self.db, self.ctx, self.people, self.office, self.licence, self.places = db, ctx, people, office, licence, places
        self.rng, self.today = random.Random(2027), ctx.today()
        self.holidays = {date.fromisoformat(d) for d in office.holidays}
        self.names, self.counts, self.paths, self.shops = set(), {}, {}, None        # shops: names that are still free, when none may come twice

    async def add(self, model, at: datetime, by: str, **values):
        row = model(id=uuid.uuid4(), created_at=at, updated_at=at, created_by=self.people[by], **values)
        self.db.add(row)
        await self.db.flush()
        self.counts[model.__tablename__] = self.counts.get(model.__tablename__, 0) + 1
        return row

    def working(self, day: date) -> bool:
        return day.weekday() not in self.office.weekend_days and day not in self.holidays

    def at(self, day: date, first: int = 8, last: int = 16) -> datetime:
        return datetime.combine(day, time(self.rng.randint(first, last), self.rng.randint(0, 59)), ZONE)

    def before(self, day: date, days: int) -> date:
        """That many working days earlier."""
        while days or not self.working(day):
            day -= timedelta(days=1)
            days -= 1 if days and self.working(day) else 0
        return day

    def dates(self, first: date, last: date, count: int) -> list[date]:
        days = [d for d in (first + timedelta(days=n) for n in range((last - first).days + 1)) if self.working(d)]
        return sorted(self.rng.choices(days, weights=[MONTHS[d.month] for d in days], k=count)) if days else []

    # ── A person with a shop
    async def holder(self, day: date) -> SimpleNamespace:
        rng, at = self.rng, self.at(day)
        while True:
            woman = rng.random() < 0.55
            family, given, shop = rng.choice(FAMILIES), rng.choice(WOMEN if woman else MEN), f"{rng.choice(SHOPS)} {rng.choice(KINDS)}"
            if (family, given) not in self.names:
                if self.shops is not None:
                    shop = self.shops.pop()
                self.names.add((family, given))
                break
        person = await self.add(Customer, at, "intake", family_kh=family[0], given_kh=given[0], family_en=family[1], given_en=given[1], dob=date(rng.randint(1962, 2002), rng.randint(1, 12), rng.randint(1, 28)), gender="FEMALE" if woman else "MALE",
                                nationality="Cambodian", phone=f"000 {rng.randint(100, 999)} {rng.randint(100, 999)}", state="CHECKED")
        number = f"000{len(self.names):06d}"
        village, home = rng.choice(self.places), rng.choice(self.places)
        await self.add(Identity, at, "intake", customer_id=person.id, nid_ciphertext=data_cipher().encrypt(number.encode()).decode(), nid_match_key=match_key(str(self.db.info["tenant_id"]), number), nid_hint=number_hint(number), state="MATCHED")
        house, street = str(rng.randint(1, 250)), str(rng.randint(1, 60))
        for kind, place, more in (("CURRENT", home, {"house_no": house, "street_no": street}), ("BIRTH", rng.choice(self.places), {})):
            await self.add(Address, at, "intake", customer_id=person.id, village_id=place.id, territory_id=place.territory_id, address_kind=kind, source_path={}, state="CONFIRMED", **more)
        company = await self.add(Company, at, "intake", customer_id=person.id, trading_name=shop, state="VERIFIED")
        stall = f"{rng.randint(1, 180):03d}"
        store = await self.add(Store, at, "intake", company_id=company.id, village_id=village.id, territory_id=village.territory_id, store_no_en=stall, store_no_kh=stall.translate(KHMER), local_numbers={"en": stall, "km": stall.translate(KHMER)}, state="CHECKED")
        path = await self.path(village)
        line = await self.add(SiteAddress, at, "intake", store_id=store.id, state="CONFIRMED", line_en=f"Stall {stall}, Street {street}, " + ", ".join(p["name_en"] for p in reversed(path)),
                              line_kh=f"តូបលេខ {stall} ផ្លូវលេខ {street} ".translate(KHMER) + " ".join(p["name_kh"] for p in reversed(path)))
        await self.add(SiteCheck, at, "intake", store_id=store.id, outcome="PASSED", checked_on=day, state="COMPLETED")
        return SimpleNamespace(person=person, store=store, premises={"trading_name": shop, "store": str(store.id), "stall_numbers": store.local_numbers, "location_version": 1, "path": path, "address_line_en": line.line_en, "address_line_kh": line.line_kh})

    async def path(self, village: Village) -> list[dict]:
        if village.id not in self.paths:
            self.paths[village.id] = await path_of(self.ctx, village)
        return self.paths[village.id]

    # ── A case and how far it came
    async def case(self, who, year: OperationYear, kind: str, day: date, goal: str, decided: date | None = None, before: Letter | None = None, before_year: str = ""):
        """goal: DRAFT, SUBMITTED, CLAIMED, RETURNED, REVIEWED, REFUSED, APPROVED or ISSUED. Clerk, reviewer and approver are three people."""
        at, rng, out = self.at(day), self.rng, SimpleNamespace(decision=None)
        state = {"CLAIMED": "SUBMITTED"}.get(goal, goal)
        out.case = case = await self.add(Application, at, "intake", customer_id=who.person.id, store_id=who.store.id, operation_year_id=year.id, request_kind=kind, state=state, submitted_at=None if goal == "DRAFT" else at,
                                         checklist_version=None if goal == "DRAFT" else 1, return_reason="The lease has run out. Please bring the new one." if goal == "RETURNED" else None)
        if kind == "RENEWAL":
            renewal = await self.add(Renewal, at, "intake", application_id=case.id, letter_id=before.id, old_letter_no=before.letter_no, state={"DRAFT": "CHECKED", "RETURNED": "CHECKED", "ISSUED": "COMPLETED", "REFUSED": "REFUSED"}.get(goal, "SUBMITTED"))
            await self.add(Eligibility, at, "intake", renewal_id=renewal.id, result="ELIGIBLE", differences=[], checked_at=at, state="CHECKED")
            await self.add(YearLink, at, "intake", renewal_id=renewal.id, operation_year_id=year.id, previous_year=before_year, state="VALIDATED")
            out.renewal = renewal
        papers = []
        for item in (await self.db.execute(select(Requirement).where(Requirement.operation_year_id == year.id, Requirement.request_kind == kind, Requirement.state == "PUBLISHED").order_by(Requirement.item_code))).scalars().all():
            data, key = sample_page(item.name_en), attachments.new_key(self.db.info["tenant_id"], "png")
            file = await self.add(Evidence, at, "intake", application_id=case.id, requirement_id=item.id, object_key=key, digest=attachments.digest(data), file_name=f"sample-{item.item_code.lower()}.png", content_type="image/png", size_bytes=len(data),
                                  storage=await store_object(key, data, "image/png") if self.save else "LOCAL", scan_result="CLEAN", state="ACCEPTED")
            papers.append({"position": item.item_code, "file": str(file.id), "digest": file.digest})
        if goal == "DRAFT":
            return out
        p = who.person
        content = {"request": {"kind": kind, "licence_year": year.year_value, "checklist_version": 1}, "premises": who.premises, "evidence": papers,
                   "applicant": {"reference": str(p.id), "family_kh": p.family_kh, "given_kh": p.given_kh, "family_en": p.family_en, "given_en": p.given_en, "dob": str(p.dob)}}
        revision = await self.add(Submission, at, "intake", application_id=case.id, revision_no=1, submitted_by="intake", payload=content, digest=seal(content), state="FROZEN", decided_by=self.people["intake"], decided_at=at)
        await self.add(CasePolicy, at, "intake", application_id=case.id, licence_class_id=self.licence.id, policy_version_id=self.licence.policy_version_id, submitted_policy_ref=self.licence.policy_version_id, review_items=[], state="BOUND")
        reviewer, approver = self.people["reviewer"], self.people["approver"]
        task = await self.add(Assignment, at, "intake", submission_id=revision.id, user_id=None if goal == "SUBMITTED" else reviewer, due_on=day + timedelta(days=14), return_reason=case.return_reason,
                              state={"SUBMITTED": "DRAFT", "CLAIMED": "CLAIMED", "RETURNED": "RETURNED"}.get(goal, "COMPLETED"))
        if goal == "RETURNED":
            await self.add(Finding, at + timedelta(minutes=40), "reviewer", assignment_id=task.id, item_code="PREMISES", severity="MANDATORY", note="The lease of the shop has run out.", state="RAISED")
        if goal in ("SUBMITTED", "CLAIMED", "RETURNED"):
            return out
        reviewed = min(self.at(self.before(decided or self.today, 1), 14), utc_now()) if decided else min(at + timedelta(hours=2), utc_now())
        reviewed = max(reviewed, at)
        refused = goal == "REFUSED"
        advice = await self.add(Recommendation, reviewed, "reviewer", assignment_id=task.id, outcome="REFUSE" if refused else "APPROVE", revision_digest=revision.digest, state="FORWARDED", decided_by=reviewer, decided_at=reviewed,
                                rationale="The shop is not at the address of the lease." if refused else rng.choice(["All documents are there and the premises were inspected.", "Complete. The price board is visible.", "Identity and lease agree with the application."]))
        signed = max(self.at(decided, 8, 10), reviewed) if decided else min(reviewed + timedelta(hours=1), utc_now())
        out.decision = await self.add(Decision, reviewed, "reviewer", recommendation_id=advice.id,
                                      **({} if goal == "REVIEWED" else {"user_id": approver, "outcome": "REFUSED" if refused else "APPROVED", "state": "REFUSED" if refused else "APPROVED", "decided_by": approver, "decided_at": signed,
                                                                         "reason": "The shop could not be found at this address." if refused else None}))
        if goal == "APPROVED":
            await self.add(Letter, signed, "approver", letter_no="", decision_id=out.decision.id, application_id=case.id, customer_id=p.id, store_id=who.store.id, operation_year_id=year.id, description_en=who.premises["address_line_en"],
                           description_kh=who.premises["address_line_kh"], state="PENDING")
        return out

    async def letter(self, who, year: OperationYear, series: NumberSeries, number: int, day: date, done, state: str = "ISSUED") -> Letter:
        at, dates, p = max(self.at(day, 11, 16), as_utc(done.decision.decided_at)), {t: format_civil(day, USUAL[t]) for t in USUAL}, who.person
        row = await self.add(Letter, at, "approver", letter_no=f"{series.prefix}{number}", series_id=series.id, decision_id=done.decision.id, application_id=done.case.id, customer_id=p.id, store_id=who.store.id, operation_year_id=year.id, issued_at=at,
                             civil_date=day, date_en=dates["en"], date_kh=dates["km"], description_en=who.premises["address_line_en"], description_kh=who.premises["address_line_kh"], state=state)
        tenant = self.ctx.me.tenant
        sealed = {"letter_no": row.letter_no, "licence_year": year.year_value, "civil_date": str(day), "date_en": row.date_en, "date_kh": row.date_kh, "office": {"code": tenant.office_code, "name": tenant.office_name},
                  "applicant": {"reference": str(p.id), "name_en": f"{p.family_en} {p.given_en}", "name_kh": f"{p.family_kh} {p.given_kh}"}, "premises": who.premises, "description_en": row.description_en, "description_kh": row.description_kh}
        await self.add(LetterSnapshot, at, "approver", letter_id=row.id, payload_json=sealed, digest=seal(sealed), state="SEALED", decided_by=self.people["approver"], decided_at=at)
        return row

    # ── A finished licence year
    async def year(self, year: OperationYear, series: NumberSeries, plan: list[tuple[int, date]], holders: list, before_year: str) -> list:
        """One letter for each free number, in the order of the days. Holders of the year before renew first."""
        renewing, now_holders, left = list(holders), [], list(plan)
        while left:
            number, day = left.pop(0)
            asked = max(self.before(day, self.rng.randint(4, 9)), year.opens_on)
            known = renewing and self.rng.random() < 0.85
            who = renewing.pop(self.rng.randrange(len(renewing))) if known else await self.holder(asked)
            before = who.letter if known else None
            done = await self.case(who, year, "RENEWAL" if known else "NEW", asked, "ISSUED", day, before, before_year)
            fate = self.rng.random()
            wrong = fate < 0.03 and left
            who.letter = await self.letter(who, year, series, number, day, done, "SUPERSEDED" if wrong else "VOIDED" if fate > 0.98 else "ISSUED")
            if wrong:           # printed with an error: the next number is the corrected letter
                first, (number, day) = who.letter, left.pop(0)
                who.letter = await self.letter(who, year, series, number, day, done)
                at = as_utc(who.letter.issued_at)
                await self.add(Replacement, at, "approver", letter_id=first.id, successor_ref=who.letter.id, reason="The name of the shop was printed wrong", state="LINKED", decided_by=self.people["approver"], decided_at=at)
            if known:
                before.state = "SUPERSEDED"
                await self.add(Succession, as_utc(who.letter.issued_at), "intake", renewal_id=done.renewal.id, letter_id=who.letter.id, effective_on=day, state="COMPLETED")
            if who.letter.state == "VOIDED":
                at = min(as_utc(who.letter.issued_at) + timedelta(days=1), utc_now())
                await self.add(Void, at, "approver", letter_id=who.letter.id, reason="The holder gave the business up", authorized_by="Director, sample order", state="CONFIRMED", decided_by=self.people["approver"], decided_at=at)
            else:
                now_holders.append(who)
        for _ in range(4 if plan else 0):       # nobody gets everything
            day = self.rng.choice(plan)[1]
            asked = max(self.before(day, 6), year.opens_on)
            await self.case(await self.holder(asked), year, "NEW", asked, "REFUSED", day)
        return now_holders

    async def desk(self, year: OperationYear, holders: list, before_year: str) -> None:
        """The coming year: work for the clerk, the reviewer and the approver. Numbers are left to the people who try the system."""
        for goal, count in DESK:
            for n in range(count):
                day = self.before(self.today, {"DRAFT": 0, "SUBMITTED": n % 4 + 1, "CLAIMED": n % 5 + 3}.get(goal, n % 5 + 5))
                day = max(day, year.opens_on)
                known = holders and n % 2 == 0
                who = holders.pop(0) if known else await self.holder(day)
                await self.case(who, year, "RENEWAL" if known else "NEW", day, goal, None, who.letter if known else None, before_year)

    async def months(self, first: date, end: date) -> None:
        taken, analyst = set((await self.db.execute(select(Period.starts_on))).scalars()), self.people["analyst"]
        while first < end:
            if first not in taken:
                done = self.at(reporting.next_month(first), 9, 11)
                month = await self.add(Period, done, "analyst", starts_on=first, ends_on=reporting.next_month(first), summary={})
                month.summary = await reporting._fill(self.ctx, month)
                month.state, month.decided_by, month.decided_at = "CLOSED", analyst, done
                run = await self.add(ReportRun, done, "analyst", period_id=month.id, jurisdiction_id=self.office.id, zone_id=ZONE.key, as_of=done, filter_json={"month": f"{first:%Y-%m}", "district": None, "request_kind": None}, result={}, decided_by=analyst, decided_at=done)
                await reporting._freeze(self.ctx, run, {})
            first = reporting.next_month(first)


async def _places(ctx: Ctx, rng: random.Random) -> list[Village]:
    """Villages for the shops: places of the imported file when there are some, confirmed as the registrar would do it."""
    imported = select(Crosswalk.target_id).where(Crosswalk.target_table == "villages", Crosswalk.state == "BOUND")
    ids = {uuid.UUID(i) for i in (await ctx.db.execute(imported)).scalars()}
    if not ids:
        return list((await ctx.db.execute(select(Village).where(Village.state == "RESOLVED", Village.territory_id.is_not(None)).order_by(Village.village_code))).scalars())
    by_district: dict[uuid.UUID, list[Village]] = {}
    for village, district in (await ctx.db.execute(select(Village, Commune.district_id).join(Commune, Commune.id == Village.commune_id).order_by(Village.village_code))).all():
        if village.id in ids:
            by_district.setdefault(district, []).append(village)
    chosen: list[Village] = []
    for group in sorted(by_district.values(), key=len, reverse=True):       # big towns have more shops
        chosen += rng.sample(group, min(len(group), 3 + len(group) // 8))
    for village in chosen:
        commune = await ctx.get(Commune, village.commune_id, "commune_id")
        district = await ctx.get(District, commune.district_id, "district_id")
        for row, state in ((await ctx.get(geography.Province, district.province_id, "province_id"), "PUBLISHED"), (district, "VALIDATED"), (commune, "VERIFIED"), (village, "RESOLVED")):
            if row.state == "DRAFT":
                await geography._confirm(state)(ctx, row, {})
    return chosen


async def load(tenant_id: uuid.UUID, save: bool) -> dict[str, int]:
    async with tenancy.tenant_session(tenant_id) as db:
        if await db.scalar(select(func.count(Event.id)).where(Event.event_type == MARK)):
            raise SystemExit("The made-up records are in this database already.")
        people = {u.username: u.id for u in (await db.execute(select(User))).scalars()}
        now = utc_now()
        me = SimpleNamespace(tenant=await db.get(Tenant, tenant_id), id=people["registrar"], username="registrar", zone=ZONE, today=lambda: now.astimezone(ZONE).date(), region=lambda *_: None)
        ctx = Ctx(db, me, None)
        office = (await db.execute(select(Jurisdiction).order_by(Jurisdiction.created_at).limit(1))).scalar_one()
        licence = (await db.execute(select(LicenceClass).join(PolicyVersion, PolicyVersion.id == LicenceClass.policy_version_id).where(PolicyVersion.state == "RATIFIED").limit(1))).scalar_one()
        years = {y.year_value: y for y in (await db.execute(select(OperationYear).where(OperationYear.state.in_(["OPEN", "CLOSED"])).order_by(OperationYear.created_at))).scalars()}
        open_series = {s.operation_year_id for s in (await db.execute(select(NumberSeries))).scalars()}
        # The history ends where the months of the first sample records begin
        end = await db.scalar(select(func.min(Period.starts_on))) or me.today().replace(day=1)
        this = str(end.year)
        earlier, coming = str(end.year - 1), str(end.year + 1)
        if any(y not in years for y in (earlier, this, coming)):
            raise SystemExit("The licence years of the sample records are missing.")
        work = SampleYears(db, ctx, people, office, licence, await _places(ctx, random.Random(27)), save)

        async def used(year: OperationYear) -> dict[int, date]:
            return {int(n): d for n, d in (await db.execute(select(Letter.letter_no, Letter.civil_date).where(Letter.operation_year_id == year.id))).all() if n.isdigit()}

        async def series_of(year: OperationYear, last: int) -> NumberSeries:
            if year.id in open_series:
                return (await db.execute(select(NumberSeries).where(NumberSeries.operation_year_id == year.id).limit(1))).scalar_one()
            return await work.add(NumberSeries, work.at(year.opens_on), "approver", jurisdiction_id=office.id, operation_year_id=year.id, prefix="", last_value=last, state="CLOSED")

        # The first year: free numbers on both sides of the letters that are there already, so that days and numbers rise together
        plan, start, low = [], date(end.year - 1, 1, 2), 1
        last_day = date(end.year - 1, 12, 30)
        for number, day in [*sorted((await used(years[earlier])).items()), (HISTORY + 1, last_day + timedelta(days=1))]:
            plan += zip(range(low, number), work.dates(start, day - timedelta(days=1), number - low))
            start, low = day + timedelta(days=1), number + 1
        holders = await work.year(years[earlier], await series_of(years[earlier], HISTORY), plan, [], "")
        taken = await used(years[this])
        series = await series_of(years[this], 0)
        free = min(taken, default=series.last_value + 1) - 1
        plan = list(zip(range(1, free + 1), work.dates(date(end.year, 1, 2), end - timedelta(days=1), free)))
        holders = await work.year(years[this], series, plan, holders, earlier)
        await work.desk(years[coming], holders, this)
        await work.months(date(end.year - 1, 1, 1), end)
        await emit_event(db, MARK, f"tenants:{tenant_id}")
        if save:
            await db.commit()
        else:
            await db.rollback()
        return work.counts


async def _shop_places(db, branch_code: str) -> list[Village]:
    """Confirmed villages of one province, spread over the districts as the imported letters of the office are. The register of places stays as it is."""
    rows = (await db.execute(select(Village, District.id).join(Commune, Commune.id == Village.commune_id).join(District, District.id == Commune.district_id).join(Province, Province.id == District.province_id)
                             .where(Province.branch_code == branch_code, Village.state == "RESOLVED").order_by(Village.village_code))).all()
    if not rows:
        raise SystemExit(f"There is no province {branch_code} with confirmed villages.")
    imported = await places_of(db, (await db.execute(select(Letter.id).where(Letter.state.in_(["IMPORTED", "VERIFIED"])))).scalars())
    letters, groups = Counter(p.district_id for p in imported.values()), {}
    for village, district in rows:
        groups.setdefault(district, []).append(village)
    return [group[n % len(group)] for district, group in groups.items() for n in range(max(len(group), 1) if not letters else 3 + letters[district])]


async def load_history(tenant_id: uuid.UUID, wanted: list[int], branch_code: str, save: bool) -> dict[str, int]:
    """Licence years with their letters, renewals and closed months. No open cases, nothing in other years.
    The present year ends before the month of the first letter that is there already, so real months hold real letters only.
    Made-up holders of the year before go on and renew."""
    async with tenancy.tenant_session(tenant_id) as db:
        people = {u.username: u.id for u in (await db.execute(select(User))).scalars()}
        now, wanted = utc_now(), sorted(set(wanted))
        if wanted != list(range(wanted[0], wanted[-1] + 1)) or wanted[-1] > now.astimezone(ZONE).year:
            raise SystemExit("Choose years that follow each other and have begun.")
        me = SimpleNamespace(tenant=await db.get(Tenant, tenant_id), id=people["registrar"], username="registrar", zone=ZONE, today=lambda: now.astimezone(ZONE).date(), region=lambda *_: None)
        ctx = Ctx(db, me, None)
        office = (await db.execute(select(Jurisdiction).order_by(Jurisdiction.created_at).limit(1))).scalar_one()
        years = {int(y.year_value): y for y in (await db.execute(select(OperationYear).where(OperationYear.jurisdiction_id == office.id))).scalars() if y.year_value.isdigit()}
        first, last = date(wanted[0], 1, 1), date(wanted[-1], 12, 31)
        if wanted[-1] == now.astimezone(ZONE).year:
            known = await db.scalar(select(func.min(Letter.civil_date)).where(Letter.civil_date >= date(wanted[-1], 1, 1)))
            last = min(d for d in (known, me.today()) if d).replace(day=1) - timedelta(days=1)
            if last.year < wanted[-1]:
                raise SystemExit(f"{wanted[-1]} has letters from January on.")
        busy = [y for y in wanted if y in years and await db.scalar(select(func.count(Letter.id)).where(Letter.operation_year_id == years[y].id))]
        if busy or await db.scalar(select(func.count(Letter.id)).where(Letter.civil_date >= first, Letter.civil_date <= last)) or await db.scalar(select(func.count(Period.id)).where(Period.starts_on >= first, Period.starts_on <= last)):
            raise SystemExit("There are letters or months in these years already.")
        work = SampleYears(db, ctx, people, office, None, await _shop_places(db, branch_code), save)
        work.holidays |= {date(y, m, d) for y in wanted for m, d in PUBLIC_HOLIDAYS}
        work.rng = random.Random(wanted[0])
        used = set((await db.execute(select(Company.trading_name))).scalars())
        work.shops = [s for s in (f"{name} {kind}" for name in SHOPS + MORE_SHOPS for kind in KINDS) if s not in used]
        work.rng.shuffle(work.shops)
        shut = {"".join(f"{c.family_kh or ''}{c.given_kh or ''}".split()) for c in (await db.execute(select(Customer))).scalars()}      # nobody gets the name of a person in the register
        work.names |= {(f, g) for f in FAMILIES for g in WOMEN + MEN if f[0] + g[0] in shut}
        holders, before = await _holders_of(db, wanted[0] - 1)
        for value in wanted:
            start, until = date(value, 1, 1), min(date(value, 12, 30), last)
            whole = before + GROWTH if before else FIRST_HISTORY
            count = round(whole * sum(MONTHS[m] for m in range(1, until.month + 1)) / sum(MONTHS.values()))
            before = whole
            opened = datetime.combine(start, time(8), ZONE)
            year = years.get(value) or await work.add(OperationYear, opened, "intake", jurisdiction_id=office.id, year_value=str(value), opens_on=start, closes_on=date(value, 12, 31), state="CLOSED")
            work.licence = await _class_of(db, work, office, value)
            series = (await db.execute(select(NumberSeries).where(NumberSeries.operation_year_id == year.id).limit(1))).scalar_one_or_none()
            if series is None:
                series = await work.add(NumberSeries, opened, "approver", jurisdiction_id=office.id, operation_year_id=year.id, prefix="", last_value=count, state="CLOSED")
            series.last_value = max(series.last_value, count)
            holders = await work.year(year, series, list(zip(range(1, count + 1), work.dates(date(value, 1, 2), until, count))), holders, str(value - 1))
        await work.months(first, last + timedelta(days=1))
        await emit_event(db, "demo_history.loaded", f"tenants:{tenant_id}", "system", {"years": wanted, "province": branch_code})
        await (db.commit() if save else db.rollback())
        return work.counts


async def _holders_of(db, value: int) -> tuple[list, int]:
    """Made-up people with a valid letter of that year, and how many letters it had."""
    mine = (await db.execute(select(Letter, Customer, Store, LetterSnapshot.payload_json).join(OperationYear, OperationYear.id == Letter.operation_year_id).join(Customer, Customer.id == Letter.customer_id).join(Store, Store.id == Letter.store_id)
                             .join(LetterSnapshot, LetterSnapshot.letter_id == Letter.id).where(OperationYear.year_value == str(value), Customer.phone.like("000 %"), LetterSnapshot.state == "SEALED").order_by(Letter.issued_at, Letter.id))).all()
    return [SimpleNamespace(person=person, store=store, premises=sealed["premises"], letter=letter) for letter, person, store, sealed in mine if letter.state == "ISSUED"], len(mine)


async def _class_of(db, work: SampleYears, office: Jurisdiction, value: int) -> LicenceClass:
    """The class of the policy that was in force in that year. Years before the first policy get a sample version of their own."""
    start, end = (datetime(y, 1, 1, tzinfo=ZONE).astimezone(timezone.utc) for y in (value, value + 1))
    rows = (await db.execute(select(PolicyVersion).where(PolicyVersion.jurisdiction_id == office.id, PolicyVersion.state == "RATIFIED").order_by(PolicyVersion.effective_at))).scalars().all()
    for row in rows:
        if as_utc(row.effective_at) <= start and (row.ends_at is None or as_utc(row.ends_at) >= end):
            return (await db.execute(select(LicenceClass).where(LicenceClass.policy_version_id == row.id).limit(1))).scalar_one()
    if any(as_utc(row.effective_at) < end and (row.ends_at is None or as_utc(row.ends_at) > start) for row in rows):
        raise SystemExit(f"The policy changed during {value}.")
    number = (await db.scalar(select(func.max(PolicyVersion.version_no)).where(PolicyVersion.jurisdiction_id == office.id)) or 0) + 1
    policy = await work.add(PolicyVersion, start, "policy", jurisdiction_id=office.id, licence_scope="MONEY_CHANGER", version_no=number, effective_at=start, ends_at=end, transition_rule="PRESERVE", evidence_ref=f"Sample: rules of {value}",
                            approver_id=work.people["approver"], created_by_user=work.people["policy"], state="RATIFIED")
    return await work.add(LicenceClass, start, "policy", policy_version_id=policy.id, class_code="STANDARD", activity_codes=["CASH_EXCHANGE"], valid_months=12, renewal_days=31, document_set=["IDENTITY", "PREMISES"], state="VALIDATED")


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--load", action="store_true", help="add the records")
    ap.add_argument("--history", type=int, nargs="+", metavar="YEAR", help="only these licence years")
    ap.add_argument("--province", metavar="CODE", help="with --history: the branch code of the province")
    a = ap.parse_args()
    if bool(a.history) != bool(a.province):
        raise SystemExit("--history and --province belong together.")
    if not get_settings().ALLOW_DEMO_LOGINS:
        raise SystemExit("Made-up records are for a test system only (ALLOW_DEMO_LOGINS=true).")
    async with AsyncSessionLocal() as db:
        tenant_id = await db.scalar(select(Jurisdiction.tenant_id).order_by(Jurisdiction.created_at).limit(1))
    if tenant_id is None:
        raise SystemExit("Start the system first, so that it makes its first sample records.")
    counts = await load_history(tenant_id, a.history, a.province, a.load) if a.history else await load(tenant_id, a.load)
    print(("Added: " if a.load else "Would add: ") + ", ".join(f"{n} {name.replace('_', ' ')}" for name, n in sorted(counts.items())))


if __name__ == "__main__":
    asyncio.run(main())

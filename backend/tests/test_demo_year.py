"""The made-up years follow the rules of the screens. Runs in its own database, because the other tests count records."""
import os
import subprocess
import sys

CHECK = r'''
import asyncio, re
from collections import Counter
from sqlalchemy import select, func
from app.core.database import AsyncSessionLocal as S, Base, engine
from app.models.licensing import *
from app.models.reporting import Period
from app.resources.intake import seal
from app.services import demo_year
from app.services.seed import seed_initial_data
from app.models.jurisdiction import Jurisdiction

async def go():
    async with engine.begin() as c: await c.run_sync(Base.metadata.create_all)
    async with S() as db: await seed_initial_data(db)
    async with S() as db:
        tenant, first = await db.scalar(select(Jurisdiction.tenant_id)), await db.scalar(select(func.count(Letter.id)))
    await demo_year.load(tenant, False)
    async with S() as db: assert await db.scalar(select(func.count(Letter.id))) == first       # a look changes nothing
    await demo_year.load(tenant, True)
    async with S() as db:
        letters = (await db.execute(select(Letter))).scalars().all()
        assert len(letters) > first + 150
        given = [(x.operation_year_id, x.letter_no) for x in letters if x.letter_no]
        assert len(given) == len(set(given))
        for year in {x.operation_year_id for x in letters}:
            order = sorted((x for x in letters if x.operation_year_id == year and x.letter_no), key=lambda x: int(x.letter_no))
            assert [x.civil_date for x in order] == sorted(x.civil_date for x in order)
        cases = {a.id: a for a in (await db.execute(select(Application))).scalars()}
        for row, revision, task in (await db.execute(select(Decision, Submission, Assignment).join(Recommendation, Recommendation.id == Decision.recommendation_id).join(Assignment, Assignment.id == Recommendation.assignment_id).join(Submission, Submission.id == Assignment.submission_id))).all():
            assert row.user_id not in (task.user_id, revision.created_by) and (row.decided_at is None or row.decided_at >= cases[revision.application_id].submitted_at)
        assert all(seal(x.payload_json) == x.digest for x in (await db.execute(select(LetterSnapshot))).scalars())
        busy = Counter((a.store_id, a.operation_year_id) for a in cases.values() if a.state != "REFUSED")
        assert max(busy.values()) == 1 or [k for k, n in busy.items() if n > 1] == []
        live = Counter((x.store_id, x.operation_year_id) for x in letters if x.state == "ISSUED")
        assert max(live.values()) == 1
        for series in (await db.execute(select(NumberSeries))).scalars():
            assert series.last_value >= max((int(x.letter_no) for x in letters if x.operation_year_id == series.operation_year_id and x.letter_no), default=0)
        months = (await db.execute(select(Period).order_by(Period.starts_on))).scalars().all()
        assert {f.severity for f in (await db.execute(select(Finding))).scalars()} <= {"MANDATORY", "MINOR"}
        assert len(months) >= 21 and sum(m.summary["total"] for m in months) > 140
    try: await demo_year.load(tenant, True)
    except SystemExit: print("all good")
asyncio.run(go())
'''


def test_two_years_follow_the_rules(tmp_path):
    env = {**os.environ, "DATABASE_URL": f"sqlite+aiosqlite:///{(tmp_path / 'years.db').as_posix()}", "UPLOAD_DIR": str(tmp_path / "up"), "PYTHONUTF8": "1", "TABLES_READY": "false"}
    done = subprocess.run([sys.executable, "-c", CHECK], env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert done.returncode == 0 and "all good" in done.stdout, done.stderr[-3000:]


HISTORY = r'''
import asyncio
from datetime import date
from sqlalchemy import delete, select, func, update
from app.core.database import AsyncSessionLocal as S, Base, engine
from app.models.geography import *
from app.models.jurisdiction import *
from app.models.licensing import *
from app.models.reporting import Period, ReportRun
from app.resources.intake import seal
from app.services import demo_year
from app.services.seed import seed_initial_data

async def go():
    async with engine.begin() as c: await c.run_sync(Base.metadata.create_all)
    async with S() as db: await seed_initial_data(db)
    async with S() as db:
        tenant = await db.scalar(select(Jurisdiction.tenant_id))
        first = await db.scalar(select(func.min(Letter.civil_date)))
        known = {f"{c.family_kh}{c.given_kh}" for c in (await db.execute(select(Customer))).scalars()}
        old = set((await db.execute(select(Letter.id))).scalars()); people = set((await db.execute(select(Customer.id))).scalars())
    a = 2018
    await demo_year.load_history(tenant, [a, a + 1], "002", False)
    async with S() as db: assert await db.scalar(select(func.count(Letter.id))) == len(old)
    await demo_year.load_history(tenant, [a, a + 1], "002", True)
    async with S() as db:
        new = [x for x in (await db.execute(select(Letter))).scalars() if x.id not in old]
        assert len(new) == 215 and {x.civil_date.year for x in new} == {a, a + 1}
        years = {y.id: int(y.year_value) for y in (await db.execute(select(OperationYear))).scalars()}
        assert all(years[x.operation_year_id] == x.civil_date.year for x in new)
        for y in (a, a + 1):
            numbers = sorted((x for x in new if x.civil_date.year == y), key=lambda x: int(x.letter_no))
            assert [int(x.letter_no) for x in numbers] == list(range(1, len(numbers) + 1)) and [x.civil_date for x in numbers] == sorted(x.civil_date for x in numbers)
        snaps = {x.letter_id: x for x in (await db.execute(select(LetterSnapshot))).scalars()}
        assert all(seal(snaps[x.id].payload_json) == snaps[x.id].digest and snaps[x.id].payload_json["premises"]["path"][0]["code"] == "002" for x in new)
        codes = {v: c for v, c in (await db.execute(select(Village.id, Province.branch_code).join(Commune, Commune.id == Village.commune_id).join(District, District.id == Commune.district_id).join(Province, Province.id == District.province_id))).all()}
        added = [c for c in (await db.execute(select(Customer))).scalars() if c.id not in people]
        ids = {c.id for c in added}
        assert {codes[x.village_id] for x in (await db.execute(select(Address))).scalars() if x.customer_id in ids} == {"002"}
        shops = [x.trading_name for x in (await db.execute(select(Company))).scalars() if x.customer_id in ids]
        names = [f"{c.family_kh}{c.given_kh}" for c in added]
        assert len(set(shops)) == len(shops) and len(set(names)) == len(names) and not set(names) & known and all(c.phone.startswith("000 ") for c in added)
        for case, policy in (await db.execute(select(Application, PolicyVersion).join(CasePolicy, CasePolicy.application_id == Application.id).join(PolicyVersion, PolicyVersion.id == CasePolicy.policy_version_id))).all():
            if case.customer_id in ids: assert policy.effective_at.date() <= case.submitted_at.date() <= policy.ends_at.date()
        months = [m for m in (await db.execute(select(Period))).scalars() if m.starts_on.year in (a, a + 1)]
        assert len(months) == 24 and all(m.state == "CLOSED" for m in months)
        assert sum(m.summary["total"] + m.summary["replacements"] for m in months) == 215
    # A year that is loaded later goes on with the same people
    await demo_year.load_history(tenant, [a + 2], "002", True)
    async with S() as db:
        later = [x for x in (await db.execute(select(Letter))).scalars() if x.civil_date and x.civil_date.year == a + 2]
        assert len(later) == 130 and len({x.customer_id for x in later} & ids) > 80
        gone = [x for x in (await db.execute(select(Letter))).scalars() if x.civil_date and x.civil_date.year == a + 1 and x.state == "SUPERSEDED"]
        assert len(gone) > 80
        made_up = (await db.execute(select(Customer).where(Customer.phone.like("000 %")))).scalars().all()
        shops = (await db.execute(select(Company.trading_name).where(Company.customer_id.in_([c.id for c in made_up])))).scalars().all()
        keys = (await db.execute(select(Identity.nid_match_key))).scalars().all()
        assert len({f"{c.family_kh}{c.given_kh}" for c in made_up}) == len(made_up) and len(set(shops)) == len(shops) and len(set(keys)) == len(keys)
    for years in ([a, a + 1], [a, a + 2], [date.today().year]):
        try: await demo_year.load_history(tenant, years, "002", True)
        except SystemExit: continue
        raise AssertionError(years)
    print("all good")
asyncio.run(go())
'''


def test_finished_years_in_one_province(tmp_path):
    env = {**os.environ, "DATABASE_URL": f"sqlite+aiosqlite:///{(tmp_path / 'history.db').as_posix()}", "UPLOAD_DIR": str(tmp_path / "up"), "PYTHONUTF8": "1", "TABLES_READY": "false", "ALLOW_DEMO_LOGINS": "true"}
    done = subprocess.run([sys.executable, "-c", HISTORY], env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert done.returncode == 0 and "all good" in done.stdout, done.stderr[-3000:]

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

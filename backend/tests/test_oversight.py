"""M12 Oversight and retention (AC-111 to AC-120)."""
import hashlib
import json
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from app.models.base import utc_now
from app.models.licensing import Customer, Letter, LetterSnapshot, OperationYear, Store
from app.models.oversight import Disposal, Event, RetentionRule
from app.resources.oversight import schedule_disposals
from app.services.common import emit_event
from tests.conftest import unique
from tests.test_access import new_person

pytestmark = pytest.mark.asyncio


async def old_letter(db, days=5000, customer=None):
    """An issued letter from long ago with its sealed contents."""
    customer = customer or (await db.execute(select(Customer).where(Customer.erased_at.is_(None)).limit(1))).scalar_one()
    number = unique("L")
    row = Letter(letter_no=number, customer_id=customer.id, store_id=(await db.execute(select(Store.id).limit(1))).scalar_one(), operation_year_id=(await db.execute(select(OperationYear.id).where(OperationYear.state == "CLOSED").limit(1))).scalar_one(),
                 issued_at=utc_now() - timedelta(days=days), state="ISSUED")
    db.add(row)
    await db.flush()
    sealed = LetterSnapshot(letter_id=row.id, payload_json={"letter_no": number}, digest=hashlib.sha256(json.dumps({"letter_no": number}).encode()).hexdigest(), state="SEALED")
    db.add(sealed)
    await db.commit()
    return row, sealed


async def test_ac111_one_issue_one_event(people, own_db):
    ref = f"letters:{unique()}"
    for _ in range(2):
        await emit_event(own_db, "letters.issued", ref, "approver", {"decision_by": "reviewer"}, once=True)
    await own_db.commit()
    assert await own_db.scalar(select(func.count(Event.id)).where(Event.object_ref == ref)) == 1
    auditor = await people("auditor")
    row = (await auditor.get(f"/events?q={ref}"))[0]
    out = (await auditor.act("events", row, "verify"))["outcome"]
    assert out["intact"] and out["same_request"][0]["object_ref"] == ref
    # Nobody writes, changes or removes an event through the API
    await auditor.call("PATCH", f"/events/{row['id']}", 405, json={"actor_ref": "x"})
    await auditor.call("DELETE", f"/events/{row['id']}", 405)


async def test_events_hold_no_identity_number(people, own_db):
    from app.core.security import data_cipher
    from app.models.licensing import Identity

    numbers = [data_cipher().decrypt(i.nid_ciphertext.encode()).decode() for i in (await own_db.execute(select(Identity))).scalars()]
    text = str([(e.object_ref, e.details) for e in (await own_db.execute(select(Event))).scalars()])
    assert numbers and not any(n in text for n in numbers)


async def test_ac113_two_grants_from_the_old_division(people):
    admin, auditor = await people("administrator"), await people("auditor")
    row, person = await new_person(people, "ANALYST")
    role = next(r for r in await admin.get("/roles?page_size=100") if r["code"] == "REGISTRAR")
    await admin.act("roles", role, "assign", user_id=row["id"], district_code="0101")
    await admin.patch("users", await admin.get(f"/users/{row['id']}"), division="Archive")
    review = await auditor.create("access-reviews", user_id=row["id"])
    assert len((await auditor.get(f"/access-reviews/{review['id']}"))["extra"]["exceptions"]) == 2
    done = await auditor.act("access-reviews", review, "complete", decision="WITHDRAW", notes="Moved to the archive")
    assert done["outcome"]["exceptions"] == 2 and done["outcome"]["result"] == "WITHDRAWN"
    await person.get("/provinces", 403)


async def rule_in_force(people, own_db, days):
    auditor = await people("auditor")
    row = await auditor.create("retention-rules", record_kind="LETTER_SNAPSHOT", duration_days=days, basis_ref="Archive decision")
    return await auditor.act("retention-rules", row, "publish")


async def test_ac115_ac119_a_hold_stops_a_removal(people, own_db):
    auditor, second = await people("auditor"), await people("auditor2")
    await rule_in_force(people, own_db, 4000)
    letter, sealed = await old_letter(own_db)
    free, free_sealed = await old_letter(own_db)
    await schedule_disposals(own_db)
    await own_db.commit()
    planned = {d["object_ref"]: d for d in await auditor.get("/disposals?state=SCHEDULED&page_size=100")}
    hold = await auditor.create("holds", letter_id=str(letter.id), reason="Court case", starts_on=str(utc_now().date() - timedelta(days=1)))
    await auditor.act("holds", hold, "place")
    kept = await second.act("disposals", planned[f"letter_snapshots:{sealed.id}"], "confirm")
    assert kept["state"] == "CANCELLED" and kept["hold_id"] == hold["id"]
    gone = await second.act("disposals", planned[f"letter_snapshots:{free_sealed.id}"], "confirm")
    assert gone["state"] == "REMOVED"
    own_db.expunge_all()
    rows = {s.id: s for s in (await own_db.execute(select(LetterSnapshot))).scalars()}
    assert rows[sealed.id].payload_json and not rows[free_sealed.id].payload_json and rows[free_sealed.id].digest


async def test_ac117_without_a_duration_nothing_is_scheduled(people, own_db):
    auditor = await people("auditor")
    draft = await auditor.create("retention-rules", record_kind="LETTER_SNAPSHOT")
    assert (await auditor.act("retention-rules", draft, "publish", 422))["code"] == "RETENTION_INCOMPLETE"
    await old_letter(own_db)
    await own_db.execute(update(RetentionRule).where(RetentionRule.state == "PUBLISHED").values(state="SUPERSEDED"))
    before = await own_db.scalar(select(func.count(Disposal.id)))
    assert await schedule_disposals(own_db) == 0 and await own_db.scalar(select(func.count(Disposal.id))) == before
    await own_db.rollback()

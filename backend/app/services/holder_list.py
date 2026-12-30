"""The lists of licence holders that the office printed from its Access database (qrymonthlyreports1 and qrymonthlyreportdistricts).

They hold names, telephone numbers and birth years, so only people who may see applicants get them (knows_applicants). Corrected against the
old reports: the gender of men, and the heading, which names the chosen days and not the month of printing."""
import re
import uuid
from datetime import date
from typing import Any, Optional

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser
from app.models.geography import District
from app.models.licensing import Company, Customer, Letter, LetterSnapshot, OperationYear, Replacement, Store
from app.resources.letters import LIVE
from app.resources.premises import of_store
from app.services.common import in_parts
from app.services.old_places import places_of, said

LISTED = [*LIVE, "IMPORTED"]          # not the voided ones: they stand for no licence


async def holders(db: AsyncSession, me: CurrentUser, start: date, end: date, district: Optional[uuid.UUID] = None) -> list[dict[str, Any]]:
    """Letters issued on these days, the highest number first (BR-RPT-03)."""
    # A letter that was renewed later stood for a licence in its time; one that was printed wrong is listed under its corrected number only
    renewed = and_(Letter.state == "SUPERSEDED", Letter.id.not_in(select(Replacement.letter_id).where(Replacement.state == "LINKED")))
    stmt = (select(Letter, OperationYear.year_value, Customer, Company.trading_name, Store).join(OperationYear, OperationYear.id == Letter.operation_year_id).outerjoin(Customer, Customer.id == Letter.customer_id)
            .outerjoin(Store, Store.id == Letter.store_id).outerjoin(Company, Company.id == Store.company_id).where(or_(Letter.state.in_(LISTED), renewed), Letter.civil_date >= start, Letter.civil_date <= end))
    region = me.region("lic", "V", "letters")
    if region is not None:
        stmt = stmt.where(of_store(Letter.store_id)(region))
    found = (await db.execute(stmt)).all()
    ids = {letter.id for letter, *_ in found}
    old, sealed = await places_of(db, ids), {}
    for part in in_parts(ids):
        sealed |= dict((await db.execute(select(LetterSnapshot.letter_id, LetterSnapshot.payload_json).where(LetterSnapshot.letter_id.in_(part), LetterSnapshot.state == "SEALED"))).tuples().all())
    codes = {d.district_code: d.id for d in (await db.execute(select(District))).scalars()}

    def number(letter: Letter) -> int:
        digits = re.findall(r"\d+", letter.letter_no or "")
        return int(digits[-1]) if digits else 0

    rows = []
    for letter, year, person, shop, store in sorted(found, key=lambda r: (r[1], number(r[0]), str(r[0].id)), reverse=True):
        place, premises = old.get(letter.id), (sealed.get(letter.id) or {}).get("premises") or {}
        path = premises.get("path") or []
        lies_in = place.district_id if place else codes.get(path[1].get("code")) if len(path) > 1 else None
        if district and lies_in != district:
            continue
        born = person.dob.year if person and person.dob else None
        rows.append({
            "ordinal": len(rows) + 1, "letter_no": letter.letter_no or "", "state": letter.state,
            "name_kh": " ".join(filter(None, [person.family_kh, person.given_kh])) if person else "", "name_en": " ".join(filter(None, [person.family_en, person.given_en])) if person else "",
            "gender": (person.gender or "") if person else "", "born": born or "", "age": letter.civil_date.year - born if born else "", "phone": said(person.phone) if person else "",
            "address": place.address_kh if place else letter.description_kh or premises.get("address_line_kh") or "",
            "stall": said(place.source.get("storenokh")) if place else (premises.get("stall_numbers") or {}).get("km") or (store.store_no_kh if store else "") or "",
            "shop": premises.get("trading_name") or shop or "", "notes": said(place.source.get("descriptionkh")) if place else ""})
    return rows

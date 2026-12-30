"""Where the shop of an imported letter lies. The old database kept the keys of its own places in the letter; the import knows what became of them."""
import uuid
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.geography import Commune, District
from app.models.licensing import LetterSnapshot
from app.models.migration import Crosswalk, SourceRow
from app.services.common import in_parts

PLACES = {"tbprovinces": "provincekh", "tbdistricts": "districtkh", "tbcommunes": "communekh"}      # the columns that the old report joined
EMPTY = " .…\u200b\u200c\u200d\ufeff"


@dataclass
class OldPlace:
    joined: bool                         # province, district and commune were all found
    district_id: Optional[uuid.UUID]
    address_kh: str
    source: dict[str, Any]               # the letter as it stood in the old database


def said(value: Any) -> str:
    """The clerks wrote dots into empty boxes."""
    text = str(value or "").strip()
    return text if text.strip(EMPTY) else ""


def _short(key: Any) -> str:
    return str(key or "").strip().lstrip("0")


async def places_of(db: AsyncSession, letter_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, OldPlace]:
    from app.services.access_import import payload

    contents: dict[uuid.UUID, dict[str, Any]] = {}
    batches: dict[uuid.UUID, uuid.UUID] = {}
    for part in in_parts(set(letter_ids)):
        for letter_id, content in (await db.execute(select(LetterSnapshot.letter_id, LetterSnapshot.payload_json).where(LetterSnapshot.letter_id.in_(part), LetterSnapshot.state == "LEGACY"))).all():
            contents[letter_id] = content or {}
        for target, batch in (await db.execute(select(Crosswalk.target_id, SourceRow.batch_id).join(SourceRow, SourceRow.id == Crosswalk.source_row_id).where(Crosswalk.target_table == "letters", Crosswalk.target_id.in_([str(i) for i in part])))).all():
            batches[uuid.UUID(target)] = batch
    wanted = {batches[i] for i in contents if i in batches}
    if not wanted:
        return {}
    exact: dict[tuple, tuple[str, str]] = {}
    loose: dict[tuple, list[tuple[str, str]]] = defaultdict(list)
    for row, target in (await db.execute(select(SourceRow, Crosswalk.target_id).join(Crosswalk, Crosswalk.source_row_id == SourceRow.id).where(SourceRow.batch_id.in_(wanted), SourceRow.table_name.in_(PLACES), Crosswalk.state == "BOUND"))).all():
        found = (target, said(payload(row).get("details")) if row.payload_encrypted else "")       # Sangkat or Khum, Krong or Srok
        exact[(row.batch_id, row.table_name, row.source_key)] = found
        loose[(row.batch_id, row.table_name, _short(row.source_key))].append(found)
    communes = {str(c.id): c.name_kh for c in (await db.execute(select(Commune))).scalars()}
    districts = {str(d.id): d.name_kh for d in (await db.execute(select(District))).scalars()}

    def look(batch: uuid.UUID, table: str, content: dict[str, Any]) -> Optional[tuple[str, str]]:
        key = content.get(PLACES[table])
        same = loose.get((batch, table, _short(key)), [])          # 21 and 021 are one place when only one row fits
        return exact.get((batch, table, str(key or ""))) or (same[0] if len(same) == 1 else None)

    out: dict[uuid.UUID, OldPlace] = {}
    for letter_id, content in contents.items():
        batch = batches.get(letter_id)
        if batch is None:
            continue
        province, district, commune = (look(batch, table, content) for table in PLACES)
        lines = [f"ភូមិ{said(content.get('villagekh'))}" if said(content.get("villagekh")) else "",
                 commune[1] + communes.get(commune[0], "") if commune else "", district[1] + districts.get(district[0], "") if district else ""]
        out[letter_id] = OldPlace(bool(province and district and commune), uuid.UUID(district[0]) if district else None, " ".join(filter(None, lines)), content)
    return out

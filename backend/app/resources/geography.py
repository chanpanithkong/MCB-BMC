"""M02 Administrative geography. Publishing a place also gives it one node in the territory tree (SRS 10.3.1)."""
from sqlalchemy import select

from app.core.exceptions import conflict, unprocessable
from app.models.geography import Commune, District, GeoChange, Province, Village
from app.models.jurisdiction import Jurisdiction, Territory
from app.services.engine import Action, Ctx, F, Resource, register

LEVELS = {Province: (1, "branch_code", None, None), District: (2, "district_code", "province_id", Province), Commune: (3, "commune_code", "district_id", District),
          Village: (4, "village_code", "commune_id", Commune)}
CODE = r"^[^\s].{0,28}[^\s]$|^[^\s]$"


async def _territory(ctx: Ctx, row) -> str | None:
    """The matching node in the first jurisdiction of the authority; the whole path above it must be there already."""
    level, code, parent_field, parent_model = LEVELS[type(row)]
    home = (await ctx.db.execute(select(Jurisdiction).where(Jurisdiction.country_code == "KH").order_by(Jurisdiction.created_at).limit(1))).scalar_one_or_none()
    if home is None:
        return None
    above = None
    if parent_model:
        above = (await ctx.get(parent_model, getattr(row, parent_field), parent_field)).territory_id
        if above is None:
            return None
    node = await ctx.db.get(Territory, row.territory_id) if row.territory_id else None
    if node is None:
        node = Territory(jurisdiction_id=home.id, level_no=level, reporting_level=level == 2, state="RESOLVED")
        ctx.db.add(node)
    node.parent_id, node.local_code, node.localized_labels = above, getattr(row, code), {"km": row.name_kh, "en": row.name_en}
    await ctx.db.flush()
    row.territory_id = node.id
    return str(node.id)


async def path_of(ctx: Ctx, row) -> list[dict]:
    """Province first. Two villages with one name differ by the communes above them (FR-017)."""
    path = []
    while row is not None:
        _, code, parent_field, parent_model = LEVELS[type(row)]
        path.insert(0, {"code": getattr(row, code), "name_kh": row.name_kh, "name_en": row.name_en})
        row = await ctx.get(parent_model, getattr(row, parent_field), parent_field) if parent_model else None
    return path


async def _path(ctx: Ctx, row) -> dict:
    return {"path": await path_of(ctx, row)}


def _confirm(done: str):
    async def run(ctx: Ctx, row, p: dict) -> dict:
        _, _, parent_field, parent_model = LEVELS[type(row)]
        if parent_model:
            expected = p.get(parent_field)
            if expected and expected != getattr(row, parent_field):
                raise unprocessable("WRONG_PARENT", "This place does not belong to the selected parent", "ទីតាំងនេះមិនស្ថិតក្រោមទីតាំងមេដែលបានជ្រើសទេ", [{"field": parent_field}])
            if (await ctx.get(parent_model, getattr(row, parent_field), parent_field)).state == "DRAFT":
                raise conflict("PARENT_NOT_READY", "Confirm the place above this one first.", "សូមបញ្ជាក់ទីតាំងខាងលើជាមុនសិន។")
        row.state = done
        return {"territory_id": await _territory(ctx, row), "path": await path_of(ctx, row)}
    return run


async def _resolve(ctx: Ctx, row: Village, p: dict) -> dict:
    outcome = await _confirm("RESOLVED")(ctx, row, p)
    same = (await ctx.db.execute(select(Village).where(Village.id != row.id, (Village.name_kh == row.name_kh) | (Village.name_en == row.name_en)))).scalars().all()
    outcome["same_name"] = [{"id": str(v.id), "code": v.village_code, "path": await path_of(ctx, v)} for v in same[:20]]
    return outcome


async def _moving(ctx: Ctx, row, data: dict) -> None:
    """A confirmed place stays under its parent; a move is a decision for a new record."""
    parent_field = LEVELS[type(row)][2]
    if parent_field and parent_field in data and data[parent_field] != getattr(row, parent_field) and row.state != "DRAFT":
        raise unprocessable("WRONG_PARENT", "A confirmed place cannot move to another parent", "ទីតាំងដែលបានបញ្ជាក់មិនអាចប្តូរទៅទីតាំងមេផ្សេងបានទេ", [{"field": parent_field}])


async def _editing(ctx: Ctx, row, data: dict) -> None:
    await _moving(ctx, row, data)
    if row.state != "DRAFT" and isinstance(row, Village) and {"name_kh", "name_en"} & set(data):
        raise conflict("INVALID_STATE", "Rename a confirmed village through a geo change.", "សូមប្តូរឈ្មោះភូមិដែលបានបញ្ជាក់តាមរយៈការផ្លាស់ប្តូរភូមិសាស្ត្រ។")
    if row.territory_id:
        node = await ctx.db.get(Territory, row.territory_id)
        node.localized_labels = {"km": data.get("name_kh", row.name_kh), "en": data.get("name_en", row.name_en)}


NAMES = [F("name_kh", "Name (Khmer)"), F("name_en", "Name (English)")]


def _place(path, model, title, ui, api, purpose, code, code_label, parent, action, done) -> Resource:
    fields = [F(code, code_label, pattern=CODE, max=30, edit=False, help="Text: leading zeros stay as they are."), *NAMES]
    params = []
    if parent:
        parent_field, parent_label, parent_path = parent
        fields.insert(0, F(parent_field, parent_label, ref=parent_path))
        params = [F(parent_field, f"Expected {parent_label.lower()}", ref=parent_path, required=False, help="Optional check: must match the stored parent.")]
    run = _resolve if model is Village else _confirm(done)
    return Resource(path=path, module="geo", model=model, title=title, ui=ui, api=api, purpose=purpose, fields=fields, label=lambda r: f"{getattr(r, code)} · {r.name_en} · {r.name_kh}",
                    search=[code, "name_kh", "name_en"], editable=None, states=["DRAFT", done], duplicate=f"DUPLICATE_{code.upper()}", order=code, parent=parent[0] if parent else None,
                    before_update=_editing, extra=_path, actions=[Action(action, action.title(), run, states=["DRAFT", done], api=f"API-GEO-{api + 4:03d}", params=params)])


register(
    _place("provinces", Province, "Provinces", "UI-GEO-01", 1, "Retain source branch codes including leading zeros.", "branch_code", "Branch code", None, "publish", "PUBLISHED"),
    _place("districts", District, "Districts", "UI-GEO-02", 6, "Filter districts by the selected parent province.", "district_code", "District code", ("province_id", "Province", "provinces"), "validate", "VALIDATED"),
    _place("communes", Commune, "Communes", "UI-GEO-03", 11, "Reject a commune outside the selected district.", "commune_code", "Commune code", ("district_id", "District", "districts"), "verify", "VERIFIED"),
    _place("villages", Village, "Villages", "UI-GEO-04", 16, "Distinguish duplicate village names by commune and source ID.", "village_code", "Village code", ("commune_id", "Commune", "communes"), "resolve", "RESOLVED"),
)


async def _apply(ctx: Ctx, row: GeoChange, p: dict) -> dict:
    """FR-019: only the register changes. Letters print from their sealed snapshot, so an old address stays as issued."""
    if row.effective_on > ctx.today():
        raise conflict("NOT_YET_EFFECTIVE", f"This change starts on {row.effective_on}.", "ការផ្លាស់ប្តូរនេះមិនទាន់ចូលជាធរមានទេ។")
    village = await ctx.get(Village, row.village_id, "village_id")
    row.old_name_kh, row.old_name_en = village.name_kh, village.name_en
    village.name_kh, village.name_en, row.state = row.new_name_kh, row.new_name_en, "APPLIED"
    if village.territory_id:
        (await ctx.db.get(Territory, village.territory_id)).localized_labels = {"km": village.name_kh, "en": village.name_en}
    return {"old_name_en": row.old_name_en, "new_name_en": village.name_en}


register(Resource(
    path="geo-changes", module="geo", model=GeoChange, title="Geo changes", ui="UI-GEO-05", api=21, purpose="Preserve issued address snapshots when a locality changes name.",
    label=lambda r: f"{r.effective_on} · {r.new_name_en}", search=["reason", "new_name_kh", "new_name_en"], states=["DRAFT", "APPLIED"],
    fields=[F("village_id", "Village", ref="villages", edit=False), F("effective_on", "Effective on", "day"), F("new_name_kh", "New name (Khmer)"), F("new_name_en", "New name (English)"), F("reason", "Reason", "long"),
            F("old_name_kh", "Former name (Khmer)", required=False, write=False, listed=False), F("old_name_en", "Former name (English)", required=False, write=False, listed=False)],
    actions=[Action("apply", "Apply", _apply, states=["DRAFT"], api="API-GEO-025", help="Changes the register. Letters issued before keep the former name.")]))

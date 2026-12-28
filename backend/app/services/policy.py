"""Rules of M13 and M14 as plain functions, so the later modules (intake, decision, issue, renewal, documents) use the same ones."""
import re
import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP, Decimal, InvalidOperation
from typing import Any, Iterable, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import conflict, unprocessable
from app.models.base import as_utc
from app.models.jurisdiction import Jurisdiction, LicenceClass, PolicyVersion, Territory
from app.models.languages import CurrencyRule, FormatProfile, LocalePack


# ─── Civil time ────────────────────────────────────────────────────────────
def day_start(day: date, zone: ZoneInfo) -> datetime:
    """Local midnight as a UTC instant. Each midnight is worked out by itself, never 24 hours after another (SRS 9.4)."""
    return datetime.combine(day, time.min, tzinfo=zone).astimezone(timezone.utc)


def month_bounds(year: int, month: int, zone: ZoneInfo) -> tuple[datetime, datetime]:
    """Half-open: start of the month, start of the next one."""
    after = date(year + month // 12, month % 12 + 1, 1)
    return day_start(date(year, month, 1), zone), day_start(after, zone)


def business_deadline(received: datetime, days: int, zone: ZoneInfo, weekend: Iterable[int], holidays: Iterable[str]) -> datetime:
    """The last second of the n-th business day after the day of receipt."""
    day, left, closed, off = received.astimezone(zone).date(), days, set(holidays), set(weekend)
    if len(off) >= 7:
        raise unprocessable("ERR_VALIDATION_FAILED", "A week needs at least one business day")
    while left > 0:
        day += timedelta(days=1)
        if day.weekday() not in off and day.isoformat() not in closed:
            left -= 1
    return day_start(day + timedelta(days=1), zone) - timedelta(seconds=1)


# ─── Policy versions ───────────────────────────────────────────────────────
async def overlapping(db: AsyncSession, policy: PolicyVersion) -> list[PolicyVersion]:
    """Half-open intervals: a version that ends at midnight does not touch the one that starts then."""
    stmt = select(PolicyVersion).where(
        PolicyVersion.jurisdiction_id == policy.jurisdiction_id, PolicyVersion.licence_scope == policy.licence_scope, PolicyVersion.state == "RATIFIED",
        PolicyVersion.id != policy.id, or_(PolicyVersion.ends_at.is_(None), PolicyVersion.ends_at > policy.effective_at))
    if policy.ends_at is not None:
        stmt = stmt.where(PolicyVersion.effective_at < policy.ends_at)
    return list((await db.execute(stmt)).scalars())


async def policy_at(db: AsyncSession, jurisdiction_id: uuid.UUID, scope: str, at: datetime) -> Optional[PolicyVersion]:
    return (await db.execute(select(PolicyVersion).where(
        PolicyVersion.jurisdiction_id == jurisdiction_id, PolicyVersion.licence_scope == scope, PolicyVersion.state == "RATIFIED",
        PolicyVersion.effective_at <= at, or_(PolicyVersion.ends_at.is_(None), PolicyVersion.ends_at > at)))).scalars().first()


def renewal_window(cls: LicenceClass, expires_on: date, on: date) -> dict[str, Any]:
    opens = expires_on - timedelta(days=cls.renewal_days)
    state = "EARLY" if on < opens else "ELIGIBLE" if on <= expires_on else "LATE"
    return {"opens_on": opens.isoformat(), "expires_on": expires_on.isoformat(), "on": on.isoformat(), "result": state}


def activity_change(cls: LicenceClass, before: list[str], wanted: list[str]) -> dict[str, Any]:
    """FR-126: any change of the permitted activities stops the automatic renewal."""
    added, removed = sorted(set(wanted) - set(before)), sorted(set(before) - set(wanted))
    return {"added": added, "removed": removed, "not_permitted": sorted(set(wanted) - set(cls.activity_codes)), "supervisor_review": bool(added or removed)}


async def territory_path(db: AsyncSession, node: Territory) -> list[Territory]:
    path, seen = [node], {node.id}
    while path[0].parent_id:
        parent = (await db.execute(select(Territory).where(Territory.id == path[0].parent_id))).scalar_one_or_none()
        if parent is None or parent.id in seen:
            raise unprocessable("TERRITORY_CYCLE", "A territory cannot be its own ancestor", "ដែនដីមិនអាចជាមេរបស់ខ្លួនឯងបានទេ", [{"field": "parent_id"}])
        path.insert(0, parent)
        seen.add(parent.id)
    return path


# ─── Languages ─────────────────────────────────────────────────────────────
LANGUAGE_TAG = r"^[a-z]{2,3}(-[A-Z][a-z]{3})?(-([A-Z]{2}|[0-9]{3}))?$"


async def published_packs(db: AsyncSession, jurisdiction_id: Optional[uuid.UUID] = None) -> dict[str, LocalePack]:
    stmt = select(LocalePack).where(LocalePack.state == "PUBLISHED").order_by(LocalePack.revision_no)
    if jurisdiction_id:
        stmt = stmt.where(LocalePack.jurisdiction_id == jurisdiction_id)
    return {p.language_tag: p for p in (await db.execute(stmt)).scalars()}


def fallback_chain(tag: str, fallbacks: dict[str, Optional[str]]) -> list[str]:
    """km -> en. Refuses a loop and a language that is not there."""
    chain = [tag]
    while (following := fallbacks.get(chain[-1])) is not None:
        if following in chain:
            raise unprocessable("FALLBACK_LOOP", f"The fallback languages form a loop: {' > '.join([*chain, following])}", "ភាសាជំនួសបង្កើតជារង្វង់", [{"field": "fallback_tag"}])
        if following not in fallbacks:
            raise unprocessable("FALLBACK_MISSING", f"The fallback language {following} is not published", f"ភាសាជំនួស {following} មិនទាន់ផ្សាយទេ", [{"field": "fallback_tag"}])
        chain.append(following)
    return chain


def merged_strings(tag: str, packs: dict[str, LocalePack]) -> dict[str, str]:
    """Texts of the language, holes filled from its fallbacks. What nobody translated stays English in the interface."""
    texts: dict[str, str] = {}
    for step in reversed(fallback_chain(tag, {t: p.fallback_tag for t, p in packs.items()})):
        texts.update({k: v for k, v in (packs[step].strings or {}).items() if v})
    return texts


# ─── Dates on documents ────────────────────────────────────────────────────
DIGITS = {"latn": "0123456789", "khmr": "០១២៣៤៥៦៧៨៩", "arab": "٠١٢٣٤٥٦٧٨٩"}
MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
          "km": ["មករា", "កុម្ភៈ", "មីនា", "មេសា", "ឧសភា", "មិថុនា", "កក្កដា", "សីហា", "កញ្ញា", "តុលា", "វិច្ឆិកា", "ធ្នូ"]}
ERA_OFFSET = {"gregorian": 0, "buddhist": 543}


def format_civil(day: date, profile: FormatProfile) -> str:
    """Works on the civil date only. No time zone takes part, so the legal day cannot move (FR-135)."""
    names = MONTHS.get(profile.language_tag.split("-")[0], MONTHS["en"])
    digits = str.maketrans("0123456789", DIGITS[profile.numbering_system])
    parts = {"yyyy": f"{day.year + ERA_OFFSET[profile.calendar_code]:04d}", "MMMM": names[day.month - 1], "MM": f"{day.month:02d}", "M": str(day.month), "dd": f"{day.day:02d}", "d": str(day.day)}
    return re.sub(r"yyyy|MMMM|MM|M|dd|d", lambda m: parts[m.group()].translate(digits), profile.date_pattern)


# ─── Money ─────────────────────────────────────────────────────────────────
ROUNDING = {"HALF_UP": ROUND_HALF_UP, "HALF_EVEN": ROUND_HALF_EVEN, "DOWN": ROUND_DOWN, "UP": ROUND_UP}


def quantize(amount: str, rule: CurrencyRule) -> dict[str, str]:
    """The rounded amount next to what was entered and the rule that rounded it (FR-137)."""
    try:
        value = Decimal(amount)
        if not value.is_finite() or value < 0 or value >= Decimal("1e14"):
            raise InvalidOperation
    except InvalidOperation:
        raise unprocessable("ERR_VALIDATION_FAILED", "Enter an amount such as 10.1250", "សូមបញ្ចូលចំនួនទឹកប្រាក់ដូចជា 10.1250", [{"field": "amount"}])
    rounded = value.quantize(Decimal(1).scaleb(-rule.fraction_digits), rounding=ROUNDING[rule.rounding_mode])
    return {"input": amount, "amount": str(rounded), "currency": rule.currency_code, "rule_id": str(rule.id)}


async def currency_rule_at(db: AsyncSession, currency: str, at: datetime) -> CurrencyRule:
    rule = (await db.execute(select(CurrencyRule).where(CurrencyRule.currency_code == currency, CurrencyRule.state == "VALIDATED", CurrencyRule.effective_at <= at)
                             .order_by(CurrencyRule.effective_at.desc()).limit(1))).scalar_one_or_none()
    if rule is None:
        raise conflict("NO_CURRENCY_RULE", f"There is no valid rule for {currency}.", f"មិនមានវិធានត្រឹមត្រូវសម្រាប់ {currency} ទេ។")
    return rule


def totals_by_currency(rows: list[dict[str, str]]) -> dict[str, str]:
    """One total per currency. Nothing is converted without an approved conversion policy (FR-138)."""
    totals: dict[str, Decimal] = {}
    for row in rows:
        totals[row["currency"]] = totals.get(row["currency"], Decimal(0)) + Decimal(row["amount"])
    return {k: str(v) for k, v in totals.items()}


# ─── Opening an office ─────────────────────────────────────────────────────
async def readiness(db: AsyncSession, office: Jurisdiction, now: datetime) -> list[dict[str, Any]]:
    """The gates before an office may work (SRS 22 and WF-13). Every open gate is named, none is skipped."""
    from app.models.privacy import DataPolicy, ResidencyRule

    policies = (await db.execute(select(PolicyVersion).where(PolicyVersion.jurisdiction_id == office.id, PolicyVersion.state == "RATIFIED"))).scalars().all()
    running = [p for p in policies if as_utc(p.effective_at) <= now and (p.ends_at is None or as_utc(p.ends_at) > now)]
    classes = (await db.execute(select(LicenceClass).where(LicenceClass.policy_version_id.in_([p.id for p in running]), LicenceClass.state == "VALIDATED"))).scalars().all() if running else []
    reporting = await db.scalar(select(Territory.id).where(Territory.jurisdiction_id == office.id, Territory.reporting_level.is_(True)).limit(1))
    rules = (await db.execute(select(ResidencyRule).where(ResidencyRule.jurisdiction_id == office.id, ResidencyRule.state == "ENFORCED", ResidencyRule.effective_at <= now))).scalars().all()
    data = (await db.execute(select(DataPolicy).where(DataPolicy.jurisdiction_id == office.id))).scalars().all()
    approved = {f for p in data if p.state == "PUBLISHED" for f in p.field_scope}
    missing = sorted({f for p in data if p.state == "DRAFT" for f in p.required_fields} - approved)
    packs = await published_packs(db, office.id)
    no_pack = [t for t in office.official_languages if t not in packs]
    return [
        {"gate": "POLICY", "label": "A ratified policy is in force", "open": not running},
        {"gate": "CLASSES", "label": "A licence class of that policy is validated", "open": not classes},
        {"gate": "TERRITORY", "label": "The territory tree has a reporting level", "open": reporting is None},
        {"gate": "LANGUAGES", "label": "Every official language is published", "open": bool(no_pack) or not office.official_languages, "missing": no_pack},
        {"gate": "DATA_LOCATION", "label": "Permitted data locations are enforced", "open": not any(r.allowed_regions for r in rules)},
        {"gate": "DATA_FIELDS", "label": "Every required field has an approved purpose", "open": bool(missing) or not approved, "missing": missing},
    ]

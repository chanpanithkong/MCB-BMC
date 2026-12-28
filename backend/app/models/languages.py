"""M14 Languages and formats."""
from sqlalchemy import UniqueConstraint

from app.models.base import Base, Record
from app.models.columns import Int, Json, OptRef, OptStr, Ref, Str, Time, fk, js, num, text, time, uid


class LocalePack(Base, Record):
    __tablename__ = "locale_packs"
    __table_args__ = (UniqueConstraint("jurisdiction_id", "language_tag", "revision_no", name="uq_locale_pack_revision"),)
    jurisdiction_id: Ref = fk("jurisdictions")
    language_tag: Str = text(20, index=True)
    direction: Str = text(3)
    revision_no: Int = num()
    fallback_tag: OptStr = text(20, null=True)
    strings: Json = js(dict)     # English text -> text of this language


class NameForm(Base, Record):
    __tablename__ = "name_forms"
    customer_id: Ref = fk("customers")
    language_tag: Str = text(20, index=True)
    display_name: Str = text(300)
    script_code: Str = text(4, index=True)
    verified_by: OptStr = text(60, null=True)
    evidence_ref: OptStr = text(null=True)
    search_aliases: Json = js(list)     # for searching only, never printed (FR-134)


class FormatProfile(Base, Record):
    __tablename__ = "format_profiles"
    jurisdiction_id: Ref = fk("jurisdictions")
    language_tag: Str = text(20)
    calendar_code: Str = text(20, index=True)
    date_pattern: Str = text(40)
    numbering_system: Str = text(10)
    first_weekday: Str = text(10)


class CurrencyRule(Base, Record):
    __tablename__ = "currency_rules"
    jurisdiction_id: Ref = fk("jurisdictions")
    currency_code: Str = text(3, index=True)
    fraction_digits: Int = num()
    rounding_mode: Str = text(12)
    effective_at: Time = time(index=True)


class TemplateReview(Base, Record):
    __tablename__ = "template_reviews"
    template_id: Ref = fk("templates")
    locale_pack_id: Ref = fk("locale_packs")
    font_digest: Str = text(64, default="")
    proof_ref: OptStr = text(null=True)
    reviewer_id: OptRef = uid()
    longest_name: Str = text(300)
    longest_address: Str = text(600)
    findings: Json = js(list)

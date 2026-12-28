"""Tables of phases 2 to 4 that phase 1 already points at: the migration loads them, and policies, holds, name forms
and privacy cases refer to them. Columns follow the SRS; their screens and endpoints come with modules M03 to M09."""
from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import mapped_column

from app.models.base import Base, Record
from app.models.columns import Flag, Int, Json, OptDay, OptRef, OptStr, OptTime, Ref, Str, Day, day, fk, flag, js, long, num, text, time


class Customer(Base, Record):
    __tablename__ = "customers"
    family_kh: OptStr = text(null=True)
    given_kh: OptStr = text(null=True)
    family_en: OptStr = text(null=True, index=True)
    given_en: OptStr = text(null=True, index=True)
    dob: OptDay = day(null=True)
    gender: OptStr = text(20, null=True)
    nationality: OptStr = text(60, null=True)
    phone: OptStr = text(40, null=True)
    erased_at: OptTime = time(null=True)


class Identity(Base, Record):
    __tablename__ = "identities"
    customer_id: Ref = fk("customers")
    nid_ciphertext: Str = long()
    nid_match_key: Str = text(64, index=True)


class Address(Base, Record):
    __tablename__ = "addresses"
    territory_id: OptRef = fk("territories", null=True)
    customer_id: Ref = fk("customers")
    village_id: OptRef = fk("villages", null=True)
    address_kind: Str = text(20)
    house_no: OptStr = text(60, null=True)
    street_no: OptStr = text(60, null=True)
    group_no: OptStr = text(60, null=True)
    source_path: Json = js(dict)         # place values of the source that match no verified village


class Company(Base, Record):
    __tablename__ = "companies"
    customer_id: Ref = fk("customers")
    trading_name: Str = text(300)


class Store(Base, Record):
    __tablename__ = "stores"
    local_numbers: Json = js(dict, null=True)
    territory_id: OptRef = fk("territories", null=True)
    company_id: Ref = fk("companies")
    village_id: OptRef = fk("villages", null=True)
    store_no_en: OptStr = text(60, null=True)
    store_no_kh: OptStr = text(60, null=True)


class OperationYear(Base, Record):
    __tablename__ = "operation_years"
    __table_args__ = (UniqueConstraint("tenant_id", "year_value", name="uq_operation_year"),)
    jurisdiction_id: OptRef = fk("jurisdictions", null=True)
    year_value: Str = text(20)
    opens_on: Day = day()
    closes_on: Day = day()


class Application(Base, Record):
    __tablename__ = "applications"
    customer_id: Ref = fk("customers")
    store_id: Ref = fk("stores")
    operation_year_id: Ref = fk("operation_years")
    request_kind: Str = text(20)
    submitted_at: OptTime = time(null=True)


class NumberSeries(Base, Record):
    __tablename__ = "number_series"
    __table_args__ = (UniqueConstraint("tenant_id", "operation_year_id", "prefix", name="uq_number_series"),)
    jurisdiction_id: OptRef = fk("jurisdictions", null=True)
    operation_year_id: Ref = fk("operation_years")
    prefix: Str = text(30, default="")
    last_value: Int = num(default=0)


class Letter(Base, Record):
    __tablename__ = "letters"
    state: Str = mapped_column("status", String(25), default="PENDING", nullable=False, index=True)
    issued_at: OptTime = time(null=True)
    series_id: OptRef = fk("number_series", null=True)
    civil_date: OptDay = day(null=True)
    customer_id: OptRef = fk("customers", null=True)
    store_id: OptRef = fk("stores", null=True)
    operation_year_id: OptRef = fk("operation_years", null=True)
    letter_no: Str = text(60, index=True)
    date_en: OptStr = text(100, null=True)
    date_kh: OptStr = text(200, null=True)
    source_status: OptStr = text(20, null=True)
    description_en: OptStr = long(null=True)
    description_kh: OptStr = long(null=True)


class LetterSnapshot(Base, Record):
    __tablename__ = "letter_snapshots"
    case_policy_id: OptRef = fk("case_policies", null=True)
    letter_id: Ref = fk("letters")
    payload_json: Json = js(dict)
    digest: Str = text(64)
    disposed: Flag = flag()


class Template(Base, Record):
    __tablename__ = "templates"
    __table_args__ = (UniqueConstraint("tenant_id", "form_kind", "variant", "locale", "revision_no", name="uq_template_revision"),)
    paper_format: Str = text(20, default="A4")
    form_kind: Str = text(40, index=True)
    variant: Str = text(20, default="A")
    locale: Str = text(20)
    revision_no: Int = num(default=1)

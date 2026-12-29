"""Applicants (M03), premises (M04), intake (M05), review (M06), letters (M07), renewal (M08), and the templates of phase 4. Columns follow the SRS; what the rules need beyond it has a comment."""
from sqlalchemy import Index, String, UniqueConstraint, text as sql
from sqlalchemy.orm import mapped_column

from app.models.base import Base, Record
from app.models.columns import Flag, Int, Json, OptDay, OptInt, OptRef, OptStr, OptTime, Ref, Str, Day, day, fk, flag, js, long, num, text, time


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
    linked_to_id: OptRef = fk("customers", null=True)      # the record to go on with, after a decision that both are one person


class Identity(Base, Record):
    __tablename__ = "identities"
    customer_id: Ref = fk("customers")
    nid_ciphertext: Str = long()
    nid_match_key: Str = text(64, index=True)
    nid_hint: OptStr = text(20, null=True)      # the last digits, all that a screen ever shows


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


class Alias(Base, Record):
    __tablename__ = "aliases"
    __table_args__ = (UniqueConstraint("tenant_id", "customer_id", "locale", "spelling", name="uq_alias"),)
    customer_id: Ref = fk("customers")
    spelling: Str = text(300, index=True)
    locale: Str = text(20)


class DuplicateCase(Base, Record):
    __tablename__ = "duplicate_cases"
    customer_id: Ref = fk("customers")
    other_ref: Ref = fk("customers")
    reason: Str = long()
    outcome: OptStr = text(20, null=True)
    notes: OptStr = long(null=True)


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
    location_version: Int = num(default=1)      # goes up with every relocation; addresses and checks belong to one version
    located_on: OptDay = day(null=True)         # first day of the present location


class SiteAddress(Base, Record):
    __tablename__ = "site_addresses"
    store_id: Ref = fk("stores")
    localized_lines: Json = js(dict, null=True)
    line_en: OptStr = text(500, null=True)
    line_kh: OptStr = text(500, null=True)
    location_version: Int = num(default=1)


class SiteChange(Base, Record):
    __tablename__ = "site_changes"
    store_id: Ref = fk("stores")
    effective_on: Day = day()
    reason: Str = long()
    new_village_id: Ref = fk("villages")
    new_store_no_en: OptStr = text(60, null=True)
    new_store_no_kh: OptStr = text(60, null=True)
    old_village_id: OptRef = fk("villages", null=True)
    old_store_no_en: OptStr = text(60, null=True)
    old_store_no_kh: OptStr = text(60, null=True)
    location_version: OptInt = num(null=True)


class SiteCheck(Base, Record):
    __tablename__ = "site_checks"
    store_id: Ref = fk("stores")
    outcome: Str = text(20)
    checked_on: Day = day()
    notes: OptStr = long(null=True)
    location_version: Int = num(default=1)


class OperationYear(Base, Record):
    __tablename__ = "operation_years"
    # One open window per office and year, even when two people press Open at the same moment
    __table_args__ = (Index("uq_open_year", "tenant_id", "jurisdiction_id", "year_value", unique=True, postgresql_where=sql("state = 'OPEN'"), sqlite_where=sql("state = 'OPEN'")),)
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
    submitted_at: OptTime = time(null=True)      # the first submission; a correction keeps it
    checklist_version: OptInt = num(null=True)
    return_reason: OptStr = long(null=True)


class Requirement(Base, Record):
    __tablename__ = "requirements"
    operation_year_id: Ref = fk("operation_years")
    request_kind: Str = text(20)
    item_code: Str = text(40, index=True)
    name_en: Str = text()
    name_kh: Str = text()
    mandatory: Flag = flag(True)
    from_version: OptInt = num(null=True)       # the versions of the checklist in which this item counts
    until_version: OptInt = num(null=True)


class Evidence(Base, Record):
    __tablename__ = "evidence"
    __table_args__ = (Index("uq_accepted_evidence", "application_id", "requirement_id", unique=True, postgresql_where=sql("state = 'ACCEPTED'"), sqlite_where=sql("state = 'ACCEPTED'")),)
    application_id: Ref = fk("applications")
    requirement_id: Ref = fk("requirements")
    object_key: Str = text(200)
    digest: Str = text(64, index=True)
    file_name: OptStr = text(null=True)
    content_type: Str = text(60)
    size_bytes: Int = num(default=0)
    storage: Str = text(10, default="LOCAL")
    scan_result: Str = text(20, default="NOT_SCANNED", index=True)
    reject_reason: OptStr = long(null=True)


class Submission(Base, Record):
    __tablename__ = "submissions"
    __table_args__ = (UniqueConstraint("tenant_id", "application_id", "revision_no", name="uq_submission_revision"),)
    application_id: Ref = fk("applications")
    revision_no: Int = num()
    submitted_by: Str = text(60)
    note: OptStr = long(null=True)
    payload: Json = js(dict)
    digest: OptStr = text(64, null=True)


class Assignment(Base, Record):
    __tablename__ = "assignments"
    # One active reviewer for a revision, even when two people claim at the same moment
    __table_args__ = (Index("uq_active_reviewer", "submission_id", unique=True, postgresql_where=sql("state in ('CLAIMED', 'COMPLETED')"), sqlite_where=sql("state in ('CLAIMED', 'COMPLETED')")),)
    submission_id: Ref = fk("submissions")
    user_id: OptRef = fk("users", null=True)      # empty while the revision waits in the queue
    due_on: Day = day()
    return_reason: OptStr = long(null=True)


class Finding(Base, Record):
    __tablename__ = "findings"
    assignment_id: Ref = fk("assignments")
    item_code: Str = text(40, index=True)
    severity: Str = text(20)
    note: Str = long()


class Correction(Base, Record):
    __tablename__ = "corrections"
    __table_args__ = (Index("uq_open_correction", "finding_id", unique=True, postgresql_where=sql("state = 'DRAFT'"), sqlite_where=sql("state = 'DRAFT'")),)
    finding_id: Ref = fk("findings")
    response: OptStr = long(null=True)
    resolved_at: OptTime = time(null=True)


class Recommendation(Base, Record):
    __tablename__ = "recommendations"
    __table_args__ = (UniqueConstraint("tenant_id", "assignment_id", name="uq_recommendation"),)
    assignment_id: Ref = fk("assignments")
    outcome: Str = text(20)
    rationale: Str = long()
    revision_digest: OptStr = text(64, null=True)      # the content the reviewer has examined


class Decision(Base, Record):
    __tablename__ = "decisions"
    __table_args__ = (UniqueConstraint("tenant_id", "recommendation_id", name="uq_decision"),)
    recommendation_id: Ref = fk("recommendations")
    user_id: OptRef = fk("users", null=True)
    outcome: OptStr = text(20, null=True)
    reason: OptStr = long(null=True)


class NumberSeries(Base, Record):
    __tablename__ = "number_series"
    __table_args__ = (UniqueConstraint("tenant_id", "operation_year_id", "prefix", name="uq_number_series"),)
    jurisdiction_id: OptRef = fk("jurisdictions", null=True)
    operation_year_id: Ref = fk("operation_years")
    prefix: Str = text(30, default="")
    last_value: Int = num(default=0)


class Letter(Base, Record):
    __tablename__ = "letters"
    __table_args__ = (
        # One licence per approved decision; a replaced letter makes room for its successor
        Index("uq_letter_of_decision", "decision_id", unique=True, postgresql_where=sql("status <> 'SUPERSEDED'"), sqlite_where=sql("status <> 'SUPERSEDED'")),
        Index("uq_letter_number", "series_id", "letter_no", unique=True, postgresql_where=sql("status <> 'PENDING'"), sqlite_where=sql("status <> 'PENDING'")),
    )
    state: Str = mapped_column("status", String(25), default="PENDING", nullable=False, index=True)
    issued_at: OptTime = time(null=True)
    series_id: OptRef = fk("number_series", null=True)
    decision_id: OptRef = fk("decisions", null=True)
    application_id: OptRef = fk("applications", null=True)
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


class Void(Base, Record):
    __tablename__ = "voids"
    __table_args__ = (UniqueConstraint("tenant_id", "letter_id", name="uq_void"),)
    letter_id: Ref = fk("letters")
    reason: Str = long()
    authorized_by: Str = text()


class Replacement(Base, Record):
    __tablename__ = "replacements"
    __table_args__ = (UniqueConstraint("tenant_id", "letter_id", name="uq_replacement"),)
    letter_id: Ref = fk("letters")
    successor_ref: OptRef = fk("letters", null=True)
    reason: Str = long()


class Renewal(Base, Record):
    __tablename__ = "renewals"
    __table_args__ = (UniqueConstraint("tenant_id", "application_id", name="uq_renewal"),)
    application_id: Ref = fk("applications")
    letter_id: OptRef = fk("letters", null=True)
    old_letter_no: Str = text(60, index=True)


class Eligibility(Base, Record):
    __tablename__ = "eligibility"
    __table_args__ = (UniqueConstraint("tenant_id", "renewal_id", name="uq_eligibility"),)
    renewal_id: Ref = fk("renewals")
    result: OptStr = text(20, null=True)
    differences: Json = js(list)
    checked_at: OptTime = time(null=True)


class YearLink(Base, Record):
    __tablename__ = "year_links"
    __table_args__ = (UniqueConstraint("tenant_id", "renewal_id", name="uq_year_link"),)
    renewal_id: Ref = fk("renewals")
    operation_year_id: Ref = fk("operation_years")
    previous_year: Str = text(20)


class RenewalDiff(Base, Record):
    __tablename__ = "renewal_diffs"
    __table_args__ = (UniqueConstraint("tenant_id", "renewal_id", "field_name", name="uq_renewal_diff"),)
    renewal_id: Ref = fk("renewals")
    field_name: Str = text(40)
    prior_value: Str = long()
    proposed_value: Str = long()


class Succession(Base, Record):
    __tablename__ = "successions"
    __table_args__ = (UniqueConstraint("tenant_id", "renewal_id", name="uq_succession"),)
    renewal_id: Ref = fk("renewals")
    letter_id: Ref = fk("letters")
    effective_on: Day = day()


class Template(Base, Record):
    __tablename__ = "templates"
    __table_args__ = (UniqueConstraint("tenant_id", "form_kind", "variant", "locale", "revision_no", name="uq_template_revision"),)
    paper_format: Str = text(20, default="A4")
    form_kind: Str = text(40, index=True)
    variant: Str = text(20, default="A")
    locale: Str = text(20)
    revision_no: Int = num(default=1)

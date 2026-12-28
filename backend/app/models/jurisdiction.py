"""M13 Jurisdiction policies."""
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import mapped_column
from sqlalchemy import String

from app.models.base import Base, Record
from app.models.columns import Flag, Int, Json, OptRef, OptStr, OptTime, Ref, Str, Time, fk, flag, js, long, num, text, time, uid


class Jurisdiction(Base, Record):
    __tablename__ = "jurisdictions"
    __table_args__ = (UniqueConstraint("tenant_id", "office_ref", name="uq_jurisdiction_office"),)
    state: Str = mapped_column("activation_state", String(25), default="DRAFT", nullable=False, index=True)
    country_code: Str = text(2, index=True)
    # The SRS types this column as a UUID without a table behind it; the name of the time zone is what every rule needs
    time_zone: Str = text(60)
    office_ref: Str = text(80)
    official_languages: Json = js(list)
    weekend_days: Json = js(list)        # 0 = Monday ... 6 = Sunday
    holidays: Json = js(list)            # ISO days that are not business days
    privacy_response_days: Int = num(default=10)


class PolicyVersion(Base, Record):
    __tablename__ = "policy_versions"
    __table_args__ = (UniqueConstraint("jurisdiction_id", "licence_scope", "version_no", name="uq_policy_version_no"),)
    created_by_user: Ref = uid(null=False)
    transition_rule: Str = text(20)      # RECHECK or PRESERVE
    licence_scope: Str = text(60, index=True)
    jurisdiction_id: Ref = fk("jurisdictions")
    effective_at: Time = time(index=True)
    ends_at: OptTime = time(null=True, index=True)
    approver_id: OptRef = uid()
    evidence_ref: Str = text()
    version_no: Int = num()


class LicenceClass(Base, Record):
    __tablename__ = "licence_classes"
    __table_args__ = (UniqueConstraint("policy_version_id", "class_code", name="uq_licence_class_code"),)
    activity_codes: Json = js(list)
    policy_version_id: Ref = fk("policy_versions")
    class_code: Str = text(30, index=True)
    valid_months: Int = num()
    renewal_days: Int = num()
    document_set: Json = js(list)


class Territory(Base, Record):
    __tablename__ = "territories"
    __table_args__ = (UniqueConstraint("jurisdiction_id", "parent_id", "local_code", name="uq_territory_code"),)
    reporting_level: Flag = flag()
    jurisdiction_id: Ref = fk("jurisdictions")
    parent_id: OptRef = fk("territories", null=True)
    level_no: Int = num()
    local_code: Str = text(30, index=True)
    localized_labels: Json = js(dict)


class CasePolicy(Base, Record):
    __tablename__ = "case_policies"
    submitted_policy_ref: OptRef = uid()     # fixed when the case is bound
    application_id: Ref = fk("applications")
    licence_class_id: Ref = fk("licence_classes")
    policy_version_id: OptRef = fk("policy_versions", null=True)
    decision_basis: OptStr = long(null=True)
    issue_basis: OptStr = long(null=True)
    review_items: Json = js(list)            # requirements that a newer policy added



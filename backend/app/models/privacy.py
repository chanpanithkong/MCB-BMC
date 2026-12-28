"""M15 Privacy and data governance."""
from sqlalchemy import String
from sqlalchemy.orm import mapped_column

from app.models.base import Base, Record
from app.models.columns import Int, Json, OptRef, OptStr, OptTime, Ref, Str, Time, fk, js, long, num, text, time, uid


class DataPolicy(Base, Record):
    __tablename__ = "data_policies"
    retention_trigger: Str = text(40)
    allowed_roles: Json = js(list)
    jurisdiction_id: Ref = fk("jurisdictions")
    purpose_code: Str = text(40, index=True)
    field_scope: Json = js(list)
    required_fields: Json = js(list)
    duration_days: Int = num()
    basis_ref: Str = text(default="")


class ResidencyRule(Base, Record):
    __tablename__ = "residency_rules"
    effective_at: Time = time()
    jurisdiction_id: Ref = fk("jurisdictions")
    dataset_type: Str = text(20, index=True)
    allowed_regions: Json = js(list)
    provider_ref: Str = text()


class PrivacyCase(Base, Record):
    __tablename__ = "privacy_cases"
    state: Str = mapped_column("review_state", String(25), default="RECEIVED", nullable=False, index=True)
    reviewer_ref: OptRef = uid()
    customer_id: Ref = fk("customers")
    jurisdiction_id: Ref = fk("jurisdictions")
    request_type: Str = text(20)
    requester_evidence: OptStr = text(null=True)
    verified_at: OptTime = time(null=True, index=True)
    received_at: Time = time()
    deadline_at: Time = time(index=True)
    decision_ref: OptStr = text(null=True)
    withheld: Json = js(list)            # names of withheld fields and why, never their values


class DocumentAmendment(Base, Record):
    """A correction next to an issued document. The sealed original is never touched (FR-146)."""

    __tablename__ = "document_amendments"
    privacy_case_id: Ref = fk("privacy_cases")
    letter_snapshot_id: Ref = fk("letter_snapshots")
    original_digest: Str = text(64)
    correction: Str = long()


class Disclosure(Base, Record):
    __tablename__ = "disclosures"
    consumed_at: OptTime = time(null=True)
    privacy_case_id: Ref = fk("privacy_cases")
    purpose_code: Str = text(40, index=True)
    recipient_ref: Str = text()
    manifest_digest: Str = text(64)
    expires_at: OptTime = time(null=True, index=True)
    manifest: Json = js(dict)            # {"fields": [...], "withheld": [{"field", "reason"}]}
    grant_digest: OptStr = text(64, null=True, index=True)
    released_by: OptRef = uid()


class ErasureJob(Base, Record):
    __tablename__ = "erasure_jobs"
    privacy_case_id: Ref = fk("privacy_cases")
    hold_id: OptRef = fk("holds", null=True)
    scheduled_at: Time = time(index=True)
    outcome: OptStr = text(40, null=True)
    proof_ref: OptStr = text(null=True)
    object_refs: Json = js(list)
    manifest: Json = js(list)            # what happened to each object

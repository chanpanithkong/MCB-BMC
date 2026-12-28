"""M16 Enterprise operations."""
from sqlalchemy import UniqueConstraint

from app.models.base import Base, Record
from app.models.columns import Int, Json, OptRef, OptStr, OptTime, Ref, Str, Time, fk, js, long, num, text, time, uid


class IdentityProvider(Base, Record):
    __tablename__ = "identity_providers"
    __table_args__ = (UniqueConstraint("tenant_id", "issuer", "client_ref", name="uq_identity_provider"),)
    issuer: Str = text(300)
    client_ref: Str = text()
    allowed_groups: Json = js(list)
    enabled_at: OptTime = time(null=True, index=True)


class FederatedIdentity(Base, Record):
    """Provider + stable subject -> one member of staff. An email address never links anybody (FR-151)."""

    __tablename__ = "federated_identities"
    __table_args__ = (UniqueConstraint("identity_provider_id", "subject_ref", name="uq_federated_subject"),)
    identity_provider_id: Ref = fk("identity_providers")
    subject_ref: Str = text()
    user_id: Ref = fk("users")
    last_event_seq: Int = num(default=0)


class ProvisioningEvent(Base, Record):
    __tablename__ = "provisioning_events"
    __table_args__ = (UniqueConstraint("identity_provider_id", "external_ref", name="uq_provisioning_event"),)
    subject_ref: Str = text()
    change_kind: Str = text(10)
    identity_provider_id: Ref = fk("identity_providers")
    user_id: Ref = fk("users")
    external_ref: Str = text()
    event_seq: Int = num()
    received_at: Time = time(index=True)


class ServiceSite(Base, Record):
    __tablename__ = "service_sites"
    writer_lease_until: OptTime = time(null=True)
    residency_rule_id: Ref = fk("residency_rules")
    region_code: Str = text(30, index=True)
    site_role: Str = text(12)            # PRIMARY, STANDBY, FENCED
    health_at: Time = time(index=True)
    fence_epoch: Int = num(default=0)
    promotion_requested_by: OptRef = uid()


class RecoveryRun(Base, Record):
    __tablename__ = "recovery_runs"
    service_site_id: Ref = fk("service_sites")
    started_at: Time = time(index=True)
    restored_at: OptTime = time(null=True, index=True)
    checkpoint_ref: Str = text()
    evidence_ref: Str = text()
    evidence: Json = js(list)            # what outside records prove, see operations_service.compare
    differences: Json = js(list)


class IncidentRecord(Base, Record):
    __tablename__ = "incident_records"
    response_log: Json = js(list)
    title: Str = text()
    severity: Str = text(10)
    detected_at: Time = time(index=True)
    owner_ref: Str = text(60)
    review_due_at: Time = time(index=True)
    contained_at: OptTime = time(null=True)
    rationale: OptStr = long(null=True)
    evidence_ref: OptStr = text(null=True)

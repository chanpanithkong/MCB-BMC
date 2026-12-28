"""M12 Oversight and retention."""
from sqlalchemy import UniqueConstraint

from app.models.base import Base, Record, TenantScoped, UUIDMixin, utc_now
from app.models.columns import Int, Json, OptInt, OptRef, OptStr, Ref, Str, Time, Day, OptDay, day, fk, js, long, num, text, time, uid


class Event(Base, UUIDMixin, TenantScoped):
    """Append-only and chained: each row carries the digest of the one before (SEC-18). The database role may only insert."""

    __tablename__ = "events"
    __table_args__ = (UniqueConstraint("tenant_id", "seq_no", name="uq_event_seq"), UniqueConstraint("tenant_id", "once_key", name="uq_event_once"))
    seq_no: Int = num()
    request_ref: Ref = uid(null=False)
    actor_ref: Str = text(60)
    event_type: Str = text(80, index=True)
    object_ref: Str = text(120, index=True)
    occurred_at: Time = time(index=True, default=utc_now)
    created_at: Time = time(default=utc_now)
    details: Json = js(dict)
    once_key: OptStr = text(200, null=True)      # set where the SRS allows only one event, e.g. the issue of a letter
    previous_digest: Str = text(64, default="")
    digest: Str = text(64)
    # The engine asks every record for these two; an event never changes
    state = "RECORDED"
    row_version = 1


class AccessReview(Base, Record):
    __tablename__ = "access_reviews"
    user_id: Ref = fk("users")
    reviewer_ref: OptStr = text(60, null=True)
    outcome: OptStr = text(40, null=True)
    findings: Json = js(list)
    notes: OptStr = long(null=True)


class Hold(Base, Record):
    __tablename__ = "holds"
    letter_id: Ref = fk("letters")
    reason: Str = long()
    starts_on: Day = day()
    released_on: OptDay = day(null=True)


class RetentionRule(Base, Record):
    __tablename__ = "retention_rules"
    record_kind: Str = text(30, index=True)
    duration_days: OptInt = num(null=True)
    basis_ref: OptStr = text(null=True)


class Disposal(Base, Record):
    __tablename__ = "disposals"
    __table_args__ = (UniqueConstraint("tenant_id", "object_ref", "retention_rule_id", name="uq_disposal_object"),)
    retention_rule_id: Ref = fk("retention_rules")
    object_ref: Str = text(120, index=True)
    authorized_by: OptStr = text(60, null=True)
    hold_id: OptRef = fk("holds", null=True)

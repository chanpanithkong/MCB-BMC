"""M11 Access migration."""
from sqlalchemy import UniqueConstraint

from app.models.base import Base, Record
from app.models.columns import Flag, Int, Json, OptRef, OptStr, Ref, Str, Time, fk, flag, js, long, num, text, time


class Batch(Base, Record):
    __tablename__ = "batches"
    __table_args__ = (UniqueConstraint("tenant_id", "file_digest", name="uq_batch_digest"),)
    file_digest: Str = text(64)
    captured_at: Time = time()
    source_name: Str = text()
    row_counts: Json = js(dict)


class SourceRow(Base, Record):
    __tablename__ = "source_rows"
    __table_args__ = (UniqueConstraint("batch_id", "table_name", "source_key", name="uq_source_row_key"),)
    batch_id: Ref = fk("batches")
    table_name: Str = text(60, index=True)
    source_key: Str = text(100)
    row_digest: Str = text(64)
    payload_encrypted: OptStr = long(null=True)
    classification: OptStr = text(40, null=True)
    inferred_approval: Flag = flag()     # always false: a legacy status proves nothing (BR-MIG-02)


class Crosswalk(Base, Record):
    __tablename__ = "crosswalks"
    __table_args__ = (UniqueConstraint("source_row_id", "target_table", name="uq_crosswalk_target"),)
    source_row_id: Ref = fk("source_rows")
    target_id: OptStr = text(36, null=True, index=True)
    target_table: Str = text(60)


class MigrationException(Base, Record):
    __tablename__ = "exceptions"
    source_row_id: Ref = fk("source_rows")
    reason: Str = long()
    resolution: OptStr = long(null=True)
    linked_row_id: OptRef = fk("source_rows", null=True)


class Reconciliation(Base, Record):
    __tablename__ = "reconciliations"
    __table_args__ = (UniqueConstraint("batch_id", "table_name", name="uq_reconciliation_table"),)
    batch_id: Ref = fk("batches")
    table_name: Str = text(60)
    staged_count: Int = num(default=0)
    loaded_count: Int = num(default=0)
    held_count: Int = num(default=0)

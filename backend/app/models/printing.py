"""M09 Document production. The table of the templates themselves is in licensing.py."""
from decimal import Decimal
from typing import Optional

from sqlalchemy import Index, Numeric, UniqueConstraint, text as sql
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Record
from app.models.columns import Int, OptInt, OptRef, OptStr, OptTime, Ref, Str, fk, long, num, text, time


class StoredFile:
    """Where a finished PDF lies. The digest stays when the file has to go."""

    object_key: Str = text(default="")
    storage: Str = text(10, default="LOCAL")
    digest: Str = text(64, default="")


class Certificate(Base, Record, StoredFile):
    __tablename__ = "certificates"
    __table_args__ = (UniqueConstraint("tenant_id", "letter_id", "template_id", name="uq_certificate"),)
    letter_id: Ref = fk("letters")
    template_id: Ref = fk("templates")
    snapshot_digest: OptStr = text(64, null=True)            # the sealed contents that were printed
    font_digest: OptStr = text(64, null=True)
    proof_id: OptRef = fk("template_reviews", null=True)     # the signed proof that allowed this layout


class Receipt(Base, Record, StoredFile):
    __tablename__ = "receipts"
    __table_args__ = (Index("uq_receipt_no", "tenant_id", "receipt_no", unique=True, postgresql_where=sql("receipt_no <> ''"), sqlite_where=sql("receipt_no <> ''")),)
    currency_rule_id: OptRef = fk("currency_rules", null=True)
    application_id: Ref = fk("applications")
    receipt_no: Str = text(60, index=True, default="")       # empty until it is recorded
    original_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(24, 8), nullable=True)
    amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    currency: OptStr = text(3, null=True)
    receipt_kind: Str = text(30)


class PrintJob(Base, Record, StoredFile):
    __tablename__ = "print_jobs"
    # One original of each document; everything after it is a marked copy
    __table_args__ = (UniqueConstraint("tenant_id", "certificate_id", name="uq_print_certificate"), UniqueConstraint("tenant_id", "submission_id", "template_id", name="uq_print_submission"),
                      UniqueConstraint("tenant_id", "receipt_id", "template_id", name="uq_print_receipt"))
    template_id: Ref = fk("templates")
    certificate_id: OptRef = fk("certificates", null=True)
    submission_id: OptRef = fk("submissions", null=True)
    receipt_id: OptRef = fk("receipts", null=True)
    copies: Int = num(default=1)
    printed_at: OptTime = time(null=True)


class Reprint(Base, Record, StoredFile):
    __tablename__ = "reprints"
    print_job_id: Ref = fk("print_jobs")
    reason: Str = long()
    requested_by: Str = text()
    copies: Int = num(default=1)
    copy_no: OptInt = num(null=True)
    printed_at: OptTime = time(null=True)

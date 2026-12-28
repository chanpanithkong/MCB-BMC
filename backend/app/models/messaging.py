"""Staff alerts that leave the system: one row per channel, one row per message sent."""
import uuid
from datetime import datetime
from typing import Any, Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import JSONType, TenantScoped, TimestampMixin, UUIDMixin, utc_now


class MessageChannel(Base, UUIDMixin, TenantScoped, TimestampMixin):
    """One way to send staff alerts: telegram, webhook, sms or email."""

    __tablename__ = "message_channels"
    __table_args__ = (UniqueConstraint("tenant_id", "kind", name="uq_message_channel_kind"),)

    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Only alerts raised after this moment are sent, so switching a channel on never sends old ones.
    active_from: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    secret_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    categories: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)


class MessageDelivery(Base, UUIDMixin, TenantScoped, TimestampMixin):
    """The outcome of every message, one row per alert, channel and recipient."""

    __tablename__ = "message_deliveries"
    __table_args__ = (UniqueConstraint("notification_id", "kind", "recipient", name="uq_message_delivery_once"),)

    notification_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("notifications.id", ondelete="SET NULL"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    recipient: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    subject: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="queued", nullable=False, index=True)  # queued | sending | sent | failed
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)

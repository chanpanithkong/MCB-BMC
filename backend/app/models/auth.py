import uuid
from datetime import datetime, date
from typing import Any, Optional
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid, false as sa_false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import JSONType, Record, RecordMixin, TenantScoped, TimestampMixin, UUIDMixin, utc_now


class Tenant(Base, RecordMixin):
    """An authority: the licensing organisation and the border between everybody's data (M01)."""

    __tablename__ = "tenants"

    office_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    office_name: Mapped[str] = mapped_column(String(200), nullable=False)
    # Set while a recovery run is open: nothing but recovery work may be written (FR-157)
    read_only: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sa_false(), nullable=False)


class Role(Base, Record):
    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("tenant_id", "role_code", name="uq_role_code"),)

    code: Mapped[str] = mapped_column("role_code", String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    title_km: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    permissions: Mapped[list["RolePermission"]] = relationship(back_populates="role", cascade="all, delete-orphan")


class RolePermission(Base, UUIDMixin, TenantScoped):
    __tablename__ = "role_permissions"
    __table_args__ = (UniqueConstraint("role_id", "module", name="uq_role_module"),)

    role_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    module: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # Letters of the SRS matrix: V view, C create, U edit, M controlled operation, A authorize
    letters: Mapped[str] = mapped_column(String(10), default="", nullable=False)

    role: Mapped["Role"] = relationship(back_populates="permissions")


class User(Base, Record):
    """Staff profile. Rights come only from grants that are running today, never from the profile itself."""

    __tablename__ = "users"

    # One name space for the whole installation, so the sign-in page needs no office code
    username: Mapped[str] = mapped_column("login_name", String(60), unique=True, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    password_hash: Mapped[str] = mapped_column(Text, default="", nullable=False)
    full_name_en: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    full_name_km: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    division: Mapped[str] = mapped_column(String(120), nullable=False)
    position: Mapped[str] = mapped_column(String(120), nullable=False)
    gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    preferred_lang: Mapped[str] = mapped_column(String(20), default="km", nullable=False)
    # PENDING (no enrolment) -> ENROLLED (own password and factor verified) -> ACTIVE <-> SUSPENDED
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Registers authorities; no other right follows from it (SRS 16.5)
    is_installation_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sa_false(), nullable=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sa_false(), nullable=False)
    enrolled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_secret: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # encrypted
    failed_logins: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Grant(Base, Record):
    """A role for one person, in one territory or district, until a day. The last day is included (FR-007)."""

    __tablename__ = "grants"

    territory_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("territories.id", ondelete="RESTRICT"), nullable=True, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    role_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    district_code: Mapped[Optional[str]] = mapped_column(String(30), nullable=True, index=True)
    expires_on: Mapped[date] = mapped_column(Date, nullable=False)
    # A grant without a place covers the whole authority and waits for a second administrator (SRS 10.3.1)
    authority_wide: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    division_at_grant: Mapped[str] = mapped_column(String(120), default="", nullable=False)


class UserSession(Base, Record):
    __tablename__ = "sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    device_ref: Mapped[str] = mapped_column(String(200), nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    # 2 = second factor given in this session; approvals and exports need it (FR-152)
    assurance: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    identity_provider_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)


class RefreshToken(Base, UUIDMixin, TenantScoped):
    __tablename__ = "refresh_tokens"

    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    token_digest: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class IdempotencyKey(Base, UUIDMixin, TenantScoped):
    """NFR-07: the same key and content within 24 hours returns the first answer; other content is a conflict."""

    __tablename__ = "idempotency_keys"
    __table_args__ = (UniqueConstraint("tenant_id", "actor_id", "operation", "key", name="uq_idempotency_key"),)

    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    operation: Mapped[str] = mapped_column(String(200), nullable=False)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)


class LoginHistory(Base, UUIDMixin, TenantScoped):
    __tablename__ = "login_history"

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    username_attempted: Mapped[str] = mapped_column(String(80), nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    failure_reason: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)


class AuditLog(Base, UUIDMixin, TenantScoped):
    __tablename__ = "audit_logs"

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    role_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    client_ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    endpoint: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    action: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    old_values: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    new_values: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)


class SystemSetting(Base, UUIDMixin, TenantScoped, TimestampMixin):
    """Profile and defaults of one authority: a single row each."""

    __tablename__ = "system_settings"

    org_name_en: Mapped[str] = mapped_column(String(150), default="ICT BMC", nullable=False)
    org_name_km: Mapped[str] = mapped_column(String(150), default="ICT BMC", nullable=False)
    logo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    address: Mapped[str] = mapped_column(Text, default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    default_lang: Mapped[str] = mapped_column(String(5), default="km", nullable=False)
    timezone: Mapped[str] = mapped_column(String(40), default="Asia/Phnom_Penh", nullable=False)
    extra: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)


class Attachment(Base, UUIDMixin, TenantScoped, TimestampMixin):
    __tablename__ = "attachments"

    entity_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    file_name: Mapped[str] = mapped_column(String(200), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream", nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    storage_backend: Mapped[str] = mapped_column(String(20), default="LOCAL", nullable=False)  # MINIO or LOCAL
    object_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)


class BackgroundJobRun(Base, UUIDMixin):
    __tablename__ = "background_job_runs"

    job_name: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default="SUCCESS", nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    ran_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)


class Notification(Base, UUIDMixin, TenantScoped, TimestampMixin):
    """In-app notification centre (bell dropdown + /notifications page)."""

    __tablename__ = "notifications"

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    role_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    severity: Mapped[str] = mapped_column(String(10), default="INFO", nullable=False)
    # Alert type; the messaging channels subscribe to these (services/messaging.py CATEGORIES)
    category: Mapped[str] = mapped_column(String(40), default="general", server_default="general", nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    href: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    entity_type: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

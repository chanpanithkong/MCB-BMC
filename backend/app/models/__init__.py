"""Import every model module here so Base.metadata sees all tables (used by create_all and Alembic)."""
from app.models.auth import (
    Attachment,
    AuditLog,
    BackgroundJobRun,
    Branch,
    DocumentSequence,
    LoginHistory,
    Notification,
    RefreshToken,
    Role,
    RolePermission,
    SystemSetting,
    TaxCode,
    Tenant,
    User,
)
from app.models.messaging import MessageChannel, MessageDelivery

# __MODULE_MODEL_IMPORTS__  (add: from app.models.<module> import ...)

__all__ = [
    "Attachment",
    "AuditLog",
    "BackgroundJobRun",
    "Branch",
    "DocumentSequence",
    "LoginHistory",
    "MessageChannel",
    "MessageDelivery",
    "Notification",
    "RefreshToken",
    "Role",
    "RolePermission",
    "SystemSetting",
    "TaxCode",
    "Tenant",
    "User",
]

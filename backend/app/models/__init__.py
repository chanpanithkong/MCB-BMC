"""Import every model module here so Base.metadata sees all tables (used by create_all and Alembic)."""
from sqlalchemy import Index

from app.core.database import Base
from app.models import auth, geography, jurisdiction, languages, licensing, messaging, migration, operations, oversight, printing, privacy, reporting  # noqa: F401

# __MODULE_MODEL_IMPORTS__  (add the module of a new phase above)

# NFR-01: every list shows the newest records of one authority first
for _mapper in Base.registry.mappers:
    _table = _mapper.local_table
    if {"tenant_id", "created_at", "id"} <= set(_table.columns.keys()):
        Index(f"ix_{_table.name}_newest", _table.c.tenant_id, _table.c.created_at.desc(), _table.c.id)

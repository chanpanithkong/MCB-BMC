"""Import every model module here so Base.metadata sees all tables (used by create_all and Alembic)."""
from app.models import auth, geography, jurisdiction, languages, licensing, messaging, migration, operations, oversight, printing, privacy, reporting  # noqa: F401

# __MODULE_MODEL_IMPORTS__  (add the module of a new phase above)

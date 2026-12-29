"""All resources of phases 1 to 3, in the order of the SRS. Importing this package fills RESOURCES and LOOKUPS."""
from app.models.licensing import Template
from app.resources import access, geography, applicants, premises, intake, review, letters, renewals, jurisdiction, languages, oversight, privacy, operations, migration  # noqa: F401
from app.services.engine import LOOKUPS

# Phase 4: until then people only choose from it
LOOKUPS["templates"] = ("doc", Template, lambda r: f"{r.form_kind} {r.variant} · {r.locale} · {r.revision_no}", ["form_kind", "locale"])

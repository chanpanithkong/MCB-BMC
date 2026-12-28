"""All resources of phases 1 and 2, in the order of the SRS. Importing this package fills RESOURCES and LOOKUPS."""
from app.models.licensing import Letter, LetterSnapshot, Template
from app.resources import access, geography, applicants, premises, intake, jurisdiction, languages, oversight, privacy, operations, migration  # noqa: F401
from app.services.engine import LOOKUPS

# Tables of phases 3 and 4: until then people only choose from them
LOOKUPS.update({
    "letters": ("lic", Letter, lambda r: r.letter_no, ["letter_no"]),
    "letter-snapshots": ("lic", LetterSnapshot, lambda r: f"#{str(r.id)[:8]} · {r.digest[:12]}", ["digest"]),
    "templates": ("doc", Template, lambda r: f"{r.form_kind} {r.variant} · {r.locale} · {r.revision_no}", ["form_kind", "locale"]),
})

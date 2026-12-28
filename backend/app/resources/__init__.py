"""All resources of phase 1, in the order of the SRS. Importing this package fills RESOURCES and LOOKUPS."""
from app.models.licensing import Application, Customer, Letter, LetterSnapshot, OperationYear, Template
from app.resources import access, geography, jurisdiction, languages, oversight, privacy, operations, migration  # noqa: F401
from app.services.engine import LOOKUPS


def _customer(r: Customer) -> str:
    return " ".join(filter(None, [r.family_en, r.given_en])) or " ".join(filter(None, [r.family_kh, r.given_kh])) or f"#{str(r.id)[:8]}"


# Tables of phases 2 to 4: phase 1 only chooses from them
LOOKUPS.update({
    "customers": ("cus", Customer, _customer, ["family_en", "given_en", "family_kh", "given_kh"]),
    "applications": ("app", Application, lambda r: f"{r.request_kind} · #{str(r.id)[:8]}", ["request_kind"]),
    "letters": ("lic", Letter, lambda r: r.letter_no, ["letter_no"]),
    "letter-snapshots": ("lic", LetterSnapshot, lambda r: f"#{str(r.id)[:8]} · {r.digest[:12]}", ["digest"]),
    "operation-years": ("ren", OperationYear, lambda r: r.year_value, ["year_value"]),
    "templates": ("doc", Template, lambda r: f"{r.form_kind} {r.variant} · {r.locale} · {r.revision_no}", ["form_kind", "locale"]),
})

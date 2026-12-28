"""Roles and rights from SRS Section 16. Letters: V view, C create, U edit, M controlled operation, A authorize.

M does NOT include the other letters: the policy manager has M on policies and still cannot ratify one (16.6).
Permission codes are written `geo.provinces:M`: module, resource, letter.
"""
from typing import Dict, Tuple

CORE_MODULES = ["dashboard", "notifications", "settings"]
SRS_MODULES: Dict[str, str] = {
    "iam": "Staff access", "geo": "Administrative geography", "cus": "Applicant register", "sit": "Business premises",
    "app": "Application intake", "rev": "Case review", "lic": "Licence letters", "ren": "Annual renewal",
    "doc": "Document production", "rpt": "Monthly reporting", "mig": "Access migration", "aud": "Oversight and retention",
    "jur": "Jurisdiction policies", "loc": "Languages and formats", "gov": "Privacy and data governance", "ops": "Enterprise operations",
}
MODULES = CORE_MODULES + list(SRS_MODULES)
LETTERS = {"view": "V", "create": "C", "update": "U", "manage": "M", "approve": "A"}

# Role code -> (title, Khmer title, description)
ROLE_DEFINITIONS: Dict[str, Tuple[str, str, str]] = {
    "ADMINISTRATOR": ("Administrator", "អ្នកគ្រប់គ្រង", "Responsible for Staff access"),
    "REGISTRAR": ("Registrar", "មន្ត្រីបញ្ជិកា", "Responsible for Administrative geography, Document production"),
    "INTAKE_CLERK": ("Intake clerk", "មន្ត្រីទទួលពាក្យ", "Responsible for Applicant register, Business premises, Application intake, Annual renewal"),
    "REVIEWER": ("Reviewer", "មន្ត្រីពិនិត្យ", "Responsible for Case review"),
    "APPROVER": ("Approver", "មន្ត្រីអនុម័ត", "Responsible for Licence letters, Case review"),
    "ANALYST": ("Analyst", "មន្ត្រីវិភាគ", "Responsible for Monthly reporting"),
    "MIGRATION_LEAD": ("Migration lead", "ប្រធានផ្ទេរទិន្នន័យ", "Responsible for Access migration"),
    "AUDITOR": ("Auditor", "សវនករ", "Responsible for Oversight and retention"),
    "POLICY_MANAGER": ("Policy manager", "អ្នកគ្រប់គ្រងគោលនយោបាយ", "Publish an authority profile"),
    "LOCALIZATION_LEAD": ("Localization lead", "ប្រធានបកប្រែភាសា", "Release a translated certificate"),
    "PRIVACY_OFFICER": ("Privacy officer", "មន្ត្រីការពារទិន្នន័យ", "Handle a personal data request"),
    "OPERATIONS_LEAD": ("Operations lead", "ប្រធានប្រតិបត្តិការ", "Recover an authority service"),
}

_EVERYBODY = {"dashboard": "V", "notifications": "V"}
DEFAULT_RBAC_MATRIX: Dict[str, Dict[str, str]] = {role: {**_EVERYBODY, **rights} for role, rights in {
    "ADMINISTRATOR": {"iam": "VCUMA", "settings": "VCUMA"},
    "REGISTRAR": {"geo": "VCUMA", "app": "V", "lic": "V", "doc": "VCUMA", "jur": "V", "loc": "VA"},
    "INTAKE_CLERK": {"geo": "V", "cus": "VCUMA", "sit": "VCUMA", "app": "VCUMA", "lic": "V", "ren": "VCUMA", "jur": "VCM", "loc": "VCM"},
    "REVIEWER": {"cus": "V", "sit": "V", "app": "V", "rev": "VCUM", "ren": "V", "jur": "V", "loc": "V"},
    "APPROVER": {"app": "V", "rev": "VA", "lic": "VCUMA", "ren": "V", "jur": "VA", "loc": "V"},
    "ANALYST": {"geo": "V", "lic": "V", "rpt": "VCUMA", "jur": "V", "loc": "V"},
    "MIGRATION_LEAD": {"mig": "VCUMA"},
    "AUDITOR": {"rev": "V", "lic": "V", "rpt": "V", "mig": "V", "aud": "VCUMA", "jur": "V", "loc": "V", "gov": "V", "ops": "V"},
    "POLICY_MANAGER": {"aud": "V", "jur": "VCUM"},
    "LOCALIZATION_LEAD": {"aud": "V", "loc": "VCUM"},
    "PRIVACY_OFFICER": {"cus": "V", "aud": "V", "gov": "VCUMA"},
    "OPERATIONS_LEAD": {"iam": "V", "aud": "V", "ops": "VCUMA"},
}.items()}

# 16.6: these roles have C, U, M and A in the module for the named resources only
ONLY_FOR: Dict[Tuple[str, str], set[str]] = {
    ("INTAKE_CLERK", "jur"): {"case-policies"},
    ("INTAKE_CLERK", "loc"): {"name-forms"},
}
# BR-IAM-03: one account never both takes in or reviews a case and authorizes it
NEVER_TOGETHER = [{"INTAKE_CLERK", "APPROVER"}, {"REVIEWER", "APPROVER"}]


def role_allows(role: str, letters: Dict[str, str], module: str, letter: str, resource: str | None = None) -> bool:
    if letter not in letters.get(module, ""):
        return False
    only = ONLY_FOR.get((role, module))
    return letter == "V" or only is None or resource in only


def clean_letters(value: str) -> str:
    return "".join(c for c in "VCUMA" if c in value.upper())

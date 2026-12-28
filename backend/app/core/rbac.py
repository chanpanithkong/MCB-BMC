"""Role & permission catalogue — GENERATED from the SRS by srs-app-builder/scripts/gen_rbac.py.

Source:  Section 'Role and Permission Matrix'. Review, then edit freely.
Flags: V=view C=create U=update D=delete A=approve J=reject P=process(post/issue/start/deliver)
       R=reverse X=cancel/void E=export/print M=manage(activate/import/configure; implies all actions)
"""
import re
from typing import Dict, List, Tuple

CORE_MODULES: List[str] = ["dashboard", "users", "roles", "settings", "notifications", "reports"]

# SRS module code -> permission key(s):
#   M01 Staff access -> users, roles
#   M02 Administrative geography -> administrative_geography
#   M03 Applicant register -> applicant_register
#   M04 Business premises -> business_premises
#   M05 Application intake -> application_intake
#   M06 Case review -> case_review
#   M07 Licence letters -> licence_letters
#   M08 Annual renewal -> annual_renewal
#   M09 Document production -> document_production
#   M10 Monthly reporting -> reports
#   M11 Access migration -> users, roles
#   M12 Oversight and retention -> oversight_retention
#   M13 Jurisdiction policies -> jurisdiction_policies
#   M14 Languages and formats -> languages_formats
#   M15 Privacy and data governance -> privacy_data_governance
#   M16 Enterprise operations -> enterprise_operations
BUSINESS_MODULES: List[str] = [
    "administrative_geography",
    "applicant_register",
    "business_premises",
    "application_intake",
    "case_review",
    "licence_letters",
    "annual_renewal",
    "document_production",
    "oversight_retention",
    "jurisdiction_policies",
    "languages_formats",
    "privacy_data_governance",
    "enterprise_operations",
]

MODULES: List[str] = CORE_MODULES + [m for m in BUSINESS_MODULES if m not in CORE_MODULES]

# Role code -> (Name EN, Name KM, Description).  TODO: fill Khmer names if the SRS gives none.
ROLE_DEFINITIONS: Dict[str, Tuple[str, str, str]] = {
    "SUPER_ADMIN": ("Super Administrator", "អ្នកគ្រប់គ្រងប្រព័ន្ធជាន់ខ្ពស់", "Full system access"),
    "ADMINISTRATOR": ("Administrator", "", "Responsible for Staff access"),
    "REGISTRAR": ("Registrar", "", "Responsible for Administrative geography, Document production"),
    "INTAKE_CLERK": ("Intake clerk", "", "Responsible for Applicant register, Business premises, Application intake, Annual renewal"),
    "REVIEWER": ("Reviewer", "", "Responsible for Case review"),
    "APPROVER": ("Approver", "", "Responsible for Licence letters, Case review"),
    "ANALYST": ("Analyst", "", "Responsible for Monthly reporting"),
    "MIGRATION_LEAD": ("Migration lead", "", "Responsible for Access migration"),
    "AUDITOR": ("Auditor", "", "Responsible for Oversight and retention"),
    "POLICY_MANAGER": ("Policy manager", "", "Publish an authority profile"),
    "LOCALIZATION_LEAD": ("Localization lead", "", "Release a translated certificate"),
    "PRIVACY_OFFICER": ("Privacy officer", "", "Handle a personal data request"),
    "OPERATIONS_LEAD": ("Operations lead", "", "Recover an authority service"),
}

DEFAULT_RBAC_MATRIX: Dict[str, Dict[str, str]] = {
    "ADMINISTRATOR": {
        "users": "V,C,U,A,M",
        "roles": "V,C,U,A,M",
    },
    "REGISTRAR": {
        "administrative_geography": "V,C,U,A,M",
        "application_intake": "V",
        "licence_letters": "V",
        "document_production": "V,C,U,A,M",
        "jurisdiction_policies": "V",
        "languages_formats": "V,A",
    },
    "INTAKE_CLERK": {
        "administrative_geography": "V",
        "applicant_register": "V,C,U,A,M",
        "business_premises": "V,C,U,A,M",
        "application_intake": "V,C,U,A,M",
        "licence_letters": "V",
        "annual_renewal": "V,C,U,A,M",
        "jurisdiction_policies": "V,C,M",
        "languages_formats": "V,C,M",
    },
    "REVIEWER": {
        "applicant_register": "V",
        "business_premises": "V",
        "application_intake": "V",
        "case_review": "V,C,U,M",
        "annual_renewal": "V",
        "jurisdiction_policies": "V",
        "languages_formats": "V",
    },
    "APPROVER": {
        "application_intake": "V",
        "case_review": "V,A",
        "licence_letters": "V,C,U,A,M",
        "annual_renewal": "V",
        "jurisdiction_policies": "V,A",
        "languages_formats": "V",
    },
    "ANALYST": {
        "administrative_geography": "V",
        "licence_letters": "V",
        "reports": "V,C,U,A,M",
        "jurisdiction_policies": "V",
        "languages_formats": "V",
    },
    "MIGRATION_LEAD": {
        "users": "V,C,U,A,M",
        "roles": "V,C,U,A,M",
    },
    "AUDITOR": {
        "case_review": "V",
        "licence_letters": "V",
        "reports": "V",
        "users": "V",
        "roles": "V",
        "oversight_retention": "V,C,U,A,M",
        "jurisdiction_policies": "V",
        "languages_formats": "V",
        "privacy_data_governance": "V",
        "enterprise_operations": "V",
    },
    "POLICY_MANAGER": {
        "oversight_retention": "V",
        "jurisdiction_policies": "V,C,U,M",
    },
    "LOCALIZATION_LEAD": {
        "oversight_retention": "V",
        "languages_formats": "V,C,U,M",
    },
    "PRIVACY_OFFICER": {
        "applicant_register": "V",
        "oversight_retention": "V",
        "privacy_data_governance": "V,C,U,M,A",
    },
    "OPERATIONS_LEAD": {
        "users": "V",
        "roles": "V",
        "oversight_retention": "V",
        "enterprise_operations": "V,C,U,M,A",
    },
}


def parse_flags(flag_str: str) -> dict[str, bool]:
    """Accepts "V,C,U" or compact SRS form "VCUDAJPXE"; dashes/blank mean no access."""
    flags = set(re.sub(r"[^VCUDAJPRXEM]", "", (flag_str or "").upper()))
    return {
        "can_view": "V" in flags,
        "can_create": "C" in flags,
        "can_update": "U" in flags,
        "can_delete": "D" in flags,
        "can_approve": "A" in flags,
        "can_reject": "J" in flags,
        "can_process": "P" in flags,
        "can_reverse": "R" in flags,
        "can_cancel": "X" in flags,
        "can_export": "E" in flags,
        "can_manage": "M" in flags,
    }

# SRS extraction summary — ICT_BMC_Money_Changer_Business_Licensing_System_SRS_v2.0

- Source: `ICT_BMC_Money_Changer_Business_Licensing_System_SRS_v2.0.md`

## Record counts
- acceptance_criterion: 253
- api_endpoint: 393
- api_summary: 16
- business_rule: 44
- db_columns: 434
- db_table_index: 80
- functional_requirement: 160
- glossary: 4
- module_summary: 16
- navigation: 17
- nfr: 52
- other: 302
- rbac_matrix: 12
- report: 19
- report_logic: 19
- role: 12
- security: 41
- state_transition: 3
- traceability: 160
- ui_mapping: 81
- ui_screen: 81
- ui_sitemap: 81
- workflow: 208

## Modules (build briefs in `modules/`)
- **M01 Staff access** → `modules/M01-staff-access.md` (10 functional requirements, 3 business rules, 5 db tables (23 columns), 27 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M02 Administrative geography** → `modules/M02-administrative-geography.md` (10 functional requirements, 3 business rules, 5 db tables (24 columns), 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M03 Applicant register** → `modules/M03-applicant-register.md` (10 functional requirements, 3 business rules, 5 db tables (30 columns), 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M04 Business premises** → `modules/M04-business-premises.md` (10 functional requirements, 3 business rules, 5 db tables (23 columns), 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M05 Application intake** → `modules/M05-application-intake.md` (10 functional requirements, 3 business rules, 5 db tables (25 columns), 1 status transitions, 24 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M06 Case review** → `modules/M06-case-review.md` (10 functional requirements, 3 business rules, 5 db tables (23 columns), 24 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M07 Licence letters** → `modules/M07-licence-letters.md` (10 functional requirements, 3 business rules, 5 db tables (32 columns), 1 status transitions, 24 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M08 Annual renewal** → `modules/M08-annual-renewal.md` (10 functional requirements, 3 business rules, 5 db tables (21 columns), 1 status transitions, 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M09 Document production** → `modules/M09-document-production.md` (10 functional requirements, 3 business rules, 5 db tables (27 columns), 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M10 Monthly reporting** → `modules/M10-monthly-reporting.md` (10 functional requirements, 3 business rules, 5 db tables (25 columns), 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M11 Access migration** → `modules/M11-access-migration.md` (10 functional requirements, 3 business rules, 5 db tables (22 columns), 24 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M12 Oversight and retention** → `modules/M12-oversight-and-retention.md` (10 functional requirements, 3 business rules, 5 db tables (23 columns), 23 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M13 Jurisdiction policies** → `modules/M13-jurisdiction-policies.md` (10 functional requirements, 2 business rules, 5 db tables (37 columns), 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M14 Languages and formats** → `modules/M14-languages-and-formats.md` (10 functional requirements, 2 business rules, 5 db tables (30 columns), 25 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M15 Privacy and data governance** → `modules/M15-privacy-and-data-governance.md` (10 functional requirements, 2 business rules, 5 db tables (35 columns), 24 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M16 Enterprise operations** → `modules/M16-enterprise-operations.md` (10 functional requirements, 2 business rules, 5 db tables (34 columns), 23 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)

- Roles: ADMI=Administrator, REGI=Registrar, INTA=Intake clerk, REVI=Reviewer, APPR=Approver, ANAL=Analyst, MIGR=Migration lead, AUDI=Auditor, POLI=Policy manager, LANG=Localization lead, PRIV=Privacy officer, OPER=Operations lead
- RBAC matrix rows: 12; column codes → modules: {"IAM": "M01", "GEO": "M02", "CUS": "M03", "SIT": "M04", "APP": "M05", "REV": "M06", "LIC": "M07", "REN": "M08", "DOC": "M09", "RPT": "M10", "MIG": "M11", "AUD": "M12", "JUR": "M13", "LOC": "M14", "GOV": "M15", "OPS": "M16"}
- 302 rows in unrecognised tables (kind 'other') — see full.md
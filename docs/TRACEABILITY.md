# Traceability — MBL SRS

Status: `todo` → `api` (backend + tests) → `ui` (page) → `done` (acceptance test passes).
Update this file as each requirement is implemented. `O` (optional) requirements may be `deferred`.

| Req ID | Prio | Module | Title | API | UI | AC / Tests | Status | Notes |
|---|---|---|---|---|---|---|---|---|
| FR-001 | M | M01 | Register tenants | API-IAM-005 | UI-IAM-01 | AC-001 AT-001 ; TS-001 | done | test_access.py |
| FR-002 | M | M01 | Inspect tenants | API-IAM-001, API-IAM-003 | UI-IAM-01 | AC-002 AT-002 | done | test_foundation.py (every list) |
| FR-003 | M | M01 | Activate users | API-IAM-010 | UI-IAM-02 | AC-003 AT-003 ; TS-002 | done | test_access.py; Extra step: enrol (temporary password, shown once) |
| FR-004 | M | M01 | Inspect users | API-IAM-006, API-IAM-008 | UI-IAM-02 | AC-004 AT-004 | done | test_foundation.py (every list) |
| FR-005 | M | M01 | Assign roles | API-IAM-015 | UI-IAM-03 | AC-005 AT-005 ; TS-003 | done | test_access.py |
| FR-006 | M | M01 | Inspect roles | API-IAM-011, API-IAM-013 | UI-IAM-03 | AC-006 AT-006 | done | test_foundation.py (every list) |
| FR-007 | M | M01 | Expire grants | API-IAM-020 | UI-IAM-04 | AC-007 AT-007 ; TS-004 | done | test_access.py; Extra steps: approve (second administrator) and revoke |
| FR-008 | M | M01 | Inspect grants | API-IAM-016, API-IAM-018 | UI-IAM-04 | AC-008 AT-008 | done | test_foundation.py (every list) |
| FR-009 | M | M01 | Revoke sessions | API-IAM-025 | UI-IAM-05 | AC-009 AT-009 ; TS-005 | done | test_access.py; Sessions start by signing in; POST is refused |
| FR-010 | M | M01 | Inspect sessions | API-IAM-021, API-IAM-023 | UI-IAM-05 | AC-010 AT-010 | done | test_foundation.py (every list) |
| FR-011 | M | M02 | Publish provinces | API-GEO-005 | UI-GEO-01 | AC-011 AT-011 ; TS-006 | done | test_geography.py |
| FR-012 | M | M02 | Inspect provinces | API-GEO-001, API-GEO-003 | UI-GEO-01 | AC-012 AT-012 | done | test_foundation.py (every list) |
| FR-013 | M | M02 | Validate districts | API-GEO-010 | UI-GEO-02 | AC-013 AT-013 ; TS-007 | done | test_geography.py |
| FR-014 | M | M02 | Inspect districts | API-GEO-006, API-GEO-008 | UI-GEO-02 | AC-014 AT-014 | done | test_foundation.py (every list) |
| FR-015 | M | M02 | Verify communes | API-GEO-015 | UI-GEO-03 | AC-015 AT-015 ; TS-008 | done | test_geography.py |
| FR-016 | M | M02 | Inspect communes | API-GEO-011, API-GEO-013 | UI-GEO-03 | AC-016 AT-016 | done | test_foundation.py (every list) |
| FR-017 | M | M02 | Resolve villages | API-GEO-020 | UI-GEO-04 | AC-017 AT-017 ; TS-009 | done | test_geography.py |
| FR-018 | M | M02 | Inspect villages | API-GEO-016, API-GEO-018 | UI-GEO-04 | AC-018 AT-018 | done | test_foundation.py (every list) |
| FR-019 | M | M02 | Apply geo changes | API-GEO-025 | UI-GEO-05 | AC-019 AT-019 ; TS-010 | done | test_geography.py |
| FR-020 | M | M02 | Inspect geo changes | API-GEO-021, API-GEO-023 | UI-GEO-05 | AC-020 AT-020 | done | test_foundation.py (every list) |
| FR-021 | M | M03 | Check customers | API-CUS-005 | UI-CUS-01 | AC-021 AT-021 ; TS-011 | done | test_intake.py; No age limit; possible duplicates are named, never merged. Only fields with a published purpose (M15) can be recorded |
| FR-022 | M | M03 | Inspect customers | API-CUS-001, API-CUS-003 | UI-CUS-01 | AC-022 AT-022 | done | test_foundation.py (every list) |
| FR-023 | M | M03 | Match identities | API-CUS-010 | UI-CUS-02 | AC-023 AT-023 ; TS-012 | done | test_intake.py; Encrypted, compared by a keyed hash per authority, only the last three digits are shown. A hit opens a duplicate case |
| FR-024 | M | M03 | Inspect identities | API-CUS-006, API-CUS-008 | UI-CUS-02 | AC-024 AT-024 | done | test_foundation.py (every list) |
| FR-025 | M | M03 | Confirm addresses | API-CUS-015 | UI-CUS-03 | AC-025 AT-025 ; TS-013 | done | test_intake.py; A new address of the same kind supersedes the old one; the other kind stays |
| FR-026 | M | M03 | Inspect addresses | API-CUS-011, API-CUS-013 | UI-CUS-03 | AC-026 AT-026 | done | test_foundation.py (every list) |
| FR-027 | M | M03 | Index aliases | API-CUS-020 | UI-CUS-04 | AC-027 AT-027 ; TS-014 | done | test_intake.py; Searchable only after Index; never printed |
| FR-028 | M | M03 | Inspect aliases | API-CUS-016, API-CUS-018 | UI-CUS-04 | AC-028 AT-028 | done | test_foundation.py (every list) |
| FR-029 | M | M03 | Resolve duplicate cases | API-CUS-025 | UI-CUS-05 | AC-029 AT-029 ; TS-015 | done | test_intake.py; Decision and notes are required; other_ref is a reference to customers instead of free text |
| FR-030 | M | M03 | Inspect duplicate cases | API-CUS-021, API-CUS-023 | UI-CUS-05 | AC-030 AT-030 | done | test_foundation.py (every list) |
| FR-031 | M | M04 | Verify companies | API-SIT-005 | UI-SIT-01 | AC-031 AT-031 ; TS-016 | done | test_intake.py; The clerk types the name once more; every space counts |
| FR-032 | M | M04 | Inspect companies | API-SIT-001, API-SIT-003 | UI-SIT-01 | AC-032 AT-032 | done | test_foundation.py (every list) |
| FR-033 | M | M04 | Check stores | API-SIT-010 | UI-SIT-02 | AC-033 AT-033 ; TS-017 | done | test_intake.py; Further languages in local_numbers |
| FR-034 | M | M04 | Inspect stores | API-SIT-006, API-SIT-008 | UI-SIT-02 | AC-034 AT-034 | done | test_foundation.py (every list) |
| FR-035 | M | M04 | Confirm site addresses | API-SIT-015 | UI-SIT-03 | AC-035 AT-035 ; TS-018 | done | test_intake.py; Required are the published official languages of the office |
| FR-036 | M | M04 | Inspect site addresses | API-SIT-011, API-SIT-013 | UI-SIT-03 | AC-036 AT-036 | done | test_foundation.py (every list) |
| FR-037 | M | M04 | Apply site changes | API-SIT-020 | UI-SIT-04 | AC-037 AT-037 ; TS-019 | done | test_intake.py; Raises the location version, ends inspections and address lines of the old place, not the residence |
| FR-038 | M | M04 | Inspect site changes | API-SIT-016, API-SIT-018 | UI-SIT-04 | AC-038 AT-038 | done | test_foundation.py (every list) |
| FR-039 | M | M04 | Complete site checks | API-SIT-025 | UI-SIT-05 | AC-039 AT-039 ; TS-020 | done | test_intake.py; Bound to the location version |
| FR-040 | M | M04 | Inspect site checks | API-SIT-021, API-SIT-023 | UI-SIT-05 | AC-040 AT-040 | done | test_foundation.py (every list) |
| FR-041 | M | M05 | Open operation years | API-APP-005 | UI-APP-01 | AC-041 AT-041 ; TS-021 | done | test_intake.py; opens_on/closes_on are the submission window. Extra step: close. A window may not overlap a closed one of the same year either |
| FR-042 | M | M05 | Inspect operation years | API-APP-001, API-APP-003 | UI-APP-01 | AC-042 AT-042 | done | test_foundation.py (every list) |
| FR-043 | M | M05 | Submit applications | API-APP-010 | UI-APP-02 | AC-043 AT-043 ; TS-022 | done | test_intake.py; Submitting freezes the next revision itself and needs all mandatory evidence. Extra step: take-back, for corrections before M06 |
| FR-044 | M | M05 | Inspect applications | API-APP-006, API-APP-008 | UI-APP-02 | AC-044 AT-044 | done | test_foundation.py (every list) |
| FR-045 | M | M05 | Publish requirements | API-APP-015 | UI-APP-03 | AC-045 AT-045 ; TS-023 | done | test_intake.py; Extra step: end. Lists are versioned per year and kind; a renewal list needs PRIOR_LETTER |
| FR-046 | M | M05 | Inspect requirements | API-APP-011, API-APP-013 | UI-APP-03 | AC-046 AT-046 | done | test_foundation.py (every list) |
| FR-047 | M | M05 | Accept evidence | API-APP-020 | UI-APP-04 | AC-047 AT-047 ; TS-024 | done | test_intake.py; Upload with content check and ClamAV scan (SEC-17), pictures are redrawn. Without the scanner files wait, there is no bypass. Extra step: reject. Files open through a link of two minutes |
| FR-048 | M | M05 | Inspect evidence | API-APP-016, API-APP-018 | UI-APP-04 | AC-048 AT-048 | done | test_foundation.py (every list) |
| FR-049 | M | M05 | Freeze submissions | API-APP-024 | UI-APP-05 | AC-049 AT-049 ; TS-025 | done | test_intake.py; No PATCH; a correction makes the next revision |
| FR-050 | M | M05 | Inspect submissions | API-APP-021, API-APP-023 | UI-APP-05 | AC-050 AT-050 | done | test_foundation.py (every list) |
| FR-051 | M | M06 | Claim assignments | API-REV-005 | UI-REV-01 | AC-051 AT-051 ; TS-026 | done | test_review.py ac051 (at the same moment on PostgreSQL) |
| FR-052 | M | M06 | Inspect assignments | API-REV-001, API-REV-003 | UI-REV-01 | AC-052 AT-052 | done | test_foundation.py (every list) |
| FR-053 | M | M06 | Raise findings | API-REV-010 | UI-REV-02 | AC-053 AT-053 ; TS-027 | done | test_review.py ac053_ac055 |
| FR-054 | M | M06 | Inspect findings | API-REV-006, API-REV-008 | UI-REV-02 | AC-054 AT-054 | done | test_foundation.py (every list) |
| FR-055 | M | M06 | Close corrections | API-REV-015 | UI-REV-03 | AC-055 AT-055 ; TS-028 | done | test_review.py ac053_ac055 |
| FR-056 | M | M06 | Inspect corrections | API-REV-011, API-REV-013 | UI-REV-03 | AC-056 AT-056 | done | test_foundation.py (every list) |
| FR-057 | M | M06 | Forward recommendations | API-REV-020 | UI-REV-04 | AC-057 AT-057 ; TS-029 | done | test_review.py ac057 |
| FR-058 | M | M06 | Inspect recommendations | API-REV-016, API-REV-018 | UI-REV-04 | AC-058 AT-058 | done | test_foundation.py (every list) |
| FR-059 | M | M06 | Authorize decisions | API-REV-024 | UI-REV-05 | AC-059 AT-059 ; TS-030 | done | test_review.py ac059, SEC-30 |
| FR-060 | M | M06 | Inspect decisions | API-REV-021, API-REV-023 | UI-REV-05 | AC-060 AT-060 | done | test_foundation.py (every list) |
| FR-061 | M | M07 | Reserve number series | API-LIC-005 | UI-LIC-01 | AC-061 AT-061 ; TS-031 | done | test_letters.py ac061 (at the same moment on PostgreSQL) |
| FR-062 | M | M07 | Inspect number series | API-LIC-001, API-LIC-003 | UI-LIC-01 | AC-062 AT-062 | done | test_foundation.py (every list) |
| FR-063 | M | M07 | Issue letters | API-LIC-010 | UI-LIC-02 | AC-063 AT-063 ; TS-032 | done | test_letters.py ac063 |
| FR-064 | M | M07 | Inspect letters | API-LIC-006, API-LIC-008 | UI-LIC-02 | AC-064 AT-064 | done | test_foundation.py (every list) |
| FR-065 | M | M07 | Seal letter snapshots | API-LIC-014 | UI-LIC-03 | AC-065 AT-065 ; TS-033 | done | test_letters.py ac065 |
| FR-066 | M | M07 | Inspect letter snapshots | API-LIC-011, API-LIC-013 | UI-LIC-03 | AC-066 AT-066 | done | test_foundation.py (every list) |
| FR-067 | M | M07 | Confirm voids | API-LIC-019 | UI-LIC-04 | AC-067 AT-067 ; TS-034 | done | test_letters.py ac067 |
| FR-068 | M | M07 | Inspect voids | API-LIC-015, API-LIC-017 | UI-LIC-04 | AC-068 AT-068 | done | test_foundation.py (every list) |
| FR-069 | M | M07 | Link replacements | API-LIC-024 | UI-LIC-05 | AC-069 AT-069 ; TS-035 | done | test_letters.py ac069 |
| FR-070 | M | M07 | Inspect replacements | API-LIC-020, API-LIC-022 | UI-LIC-05 | AC-070 AT-070 | done | test_foundation.py (every list) |
| FR-071 | M | M08 | Link renewals | API-REN-005 | UI-REN-01 | AC-071 AT-071 ; TS-036 | done | test_renewals.py ac071 |
| FR-072 | M | M08 | Inspect renewals | API-REN-001, API-REN-003 | UI-REN-01 | AC-072 AT-072 | done | test_foundation.py (every list) |
| FR-073 | M | M08 | Check eligibility | API-REN-010 | UI-REN-02 | AC-073 AT-073 ; TS-037 | done | test_renewals.py ac073 |
| FR-074 | M | M08 | Inspect eligibility | API-REN-006, API-REN-008 | UI-REN-02 | AC-074 AT-074 | done | test_foundation.py (every list) |
| FR-075 | M | M08 | Validate year links | API-REN-015 | UI-REN-03 | AC-075 AT-075 ; TS-038 | done | test_renewals.py ac075 |
| FR-076 | M | M08 | Inspect year links | API-REN-011, API-REN-013 | UI-REN-03 | AC-076 AT-076 | done | test_foundation.py (every list) |
| FR-077 | M | M08 | Acknowledge renewal diffs | API-REN-020 | UI-REN-04 | AC-077 AT-077 ; TS-039 | done | test_renewals.py ac077 |
| FR-078 | M | M08 | Inspect renewal diffs | API-REN-016, API-REN-018 | UI-REN-04 | AC-078 AT-078 | done | test_foundation.py (every list) |
| FR-079 | M | M08 | Complete successions | API-REN-025 | UI-REN-05 | AC-079 AT-079 ; TS-040 | done | test_renewals.py ac079 |
| FR-080 | M | M08 | Inspect successions | API-REN-021, API-REN-023 | UI-REN-05 | AC-080 AT-080 | done | test_foundation.py (every list) |
| FR-081 | M | M09 | Publish templates | API-DOC-005 | UI-DOC-01 | AC-081 AT-081 ; TS-041 | done | test_documents.py ac081 |
| FR-082 | M | M09 | Inspect templates | API-DOC-001, API-DOC-003 | UI-DOC-01 | AC-082 AT-082 | done | test_foundation.py (every list) |
| FR-083 | M | M09 | Render certificates | API-DOC-010 | UI-DOC-02 | AC-083 AT-083 ; TS-042 | done | test_documents.py ac083 |
| FR-084 | M | M09 | Inspect certificates | API-DOC-006, API-DOC-008 | UI-DOC-02 | AC-084 AT-084 | done | test_foundation.py (every list) |
| FR-085 | M | M09 | Record receipts | API-DOC-015 | UI-DOC-03 | AC-085 AT-085 ; TS-043 | done | test_documents.py ac085; collecting payments stays off until finance approves it |
| FR-086 | M | M09 | Inspect receipts | API-DOC-011, API-DOC-013 | UI-DOC-03 | AC-086 AT-086 | done | test_foundation.py (every list) |
| FR-087 | M | M09 | Release print jobs | API-DOC-020 | UI-DOC-04 | AC-087 AT-087 ; TS-044 | done | test_documents.py ac087 |
| FR-088 | M | M09 | Inspect print jobs | API-DOC-016, API-DOC-018 | UI-DOC-04 | AC-088 AT-088 | done | test_foundation.py (every list) |
| FR-089 | M | M09 | Approve reprints | API-DOC-025 | UI-DOC-05 | AC-089 AT-089 ; TS-045 | done | test_documents.py ac089 |
| FR-090 | M | M09 | Inspect reprints | API-DOC-021, API-DOC-023 | UI-DOC-05 | AC-090 AT-090 | done | test_foundation.py (every list) |
| FR-091 | M | M10 | Close periods | API-RPT-005 | UI-RPT-01 | AC-091 AT-091 ; TS-046 | done | test_reporting.py ac091, nfr52 |
| FR-092 | M | M10 | Inspect periods | API-RPT-001, API-RPT-003 | UI-RPT-01 | AC-092 AT-092 | done | test_foundation.py (every list) |
| FR-093 | M | M10 | Calculate district totals | API-RPT-010 | UI-RPT-02 | AC-093 AT-093 ; TS-047 | done | test_reporting.py ac093 |
| FR-094 | M | M10 | Inspect district totals | API-RPT-006, API-RPT-008 | UI-RPT-02 | AC-094 AT-094 | done | test_foundation.py (every list) |
| FR-095 | M | M10 | Rank monthly rows | API-RPT-015 | UI-RPT-03 | AC-095 AT-095 ; TS-048 | done | test_reporting.py ac095 |
| FR-096 | M | M10 | Inspect monthly rows | API-RPT-011, API-RPT-013 | UI-RPT-03 | AC-096 AT-096 | done | test_foundation.py (every list) |
| FR-097 | M | M10 | Freeze report runs | API-RPT-020 | UI-RPT-04 | AC-097 AT-097 ; TS-049 | done | test_reporting.py ac097 |
| FR-098 | M | M10 | Inspect report runs | API-RPT-016, API-RPT-018 | UI-RPT-04 | AC-098 AT-098 | done | test_foundation.py (every list) |
| FR-099 | M | M10 | Expire exports | API-RPT-025 | UI-RPT-05 | AC-099 AT-099 ; TS-050 | done | test_reporting.py ac099, sec38 |
| FR-100 | M | M10 | Inspect exports | API-RPT-021, API-RPT-023 | UI-RPT-05 | AC-100 AT-100 | done | test_foundation.py (every list) |
| FR-101 | M | M11 | Stage batches | API-MIG-005 | UI-MIG-01 | AC-101 AT-101 ; TS-051 | done | test_migration.py; Batches are made by upload only: POST /batches answers 422 UPLOAD_NEEDED. Tried with the real file of 28 December 2026: 933 of 933 rows loaded, numbers equal. Codes 21 and 021 are one code; dots, `No` as identity number and the day of entry as birth date count as empty; an open number series goes on after the highest imported number |
| FR-102 | M | M11 | Inspect batches | API-MIG-001, API-MIG-003 | UI-MIG-01 | AC-102 AT-102 | done | test_foundation.py (every list) |
| FR-103 | M | M11 | Classify source rows | API-MIG-009 | UI-MIG-02 | AC-103 AT-103 ; TS-052 | done | test_migration.py; Source rows come from a batch; they cannot be created or changed by hand |
| FR-104 | M | M11 | Inspect source rows | API-MIG-006, API-MIG-008 | UI-MIG-02 | AC-104 AT-104 | done | test_foundation.py (every list) |
| FR-105 | M | M11 | Bind crosswalks | API-MIG-014 | UI-MIG-03 | AC-105 AT-105 ; TS-053 | done | test_migration.py |
| FR-106 | M | M11 | Inspect crosswalks | API-MIG-010, API-MIG-012 | UI-MIG-03 | AC-106 AT-106 | done | test_foundation.py (every list) |
| FR-107 | M | M11 | Resolve exceptions | API-MIG-019 | UI-MIG-04 | AC-107 AT-107 ; TS-054 | done | test_migration.py |
| FR-108 | M | M11 | Inspect exceptions | API-MIG-015, API-MIG-017 | UI-MIG-04 | AC-108 AT-108 | done | test_foundation.py (every list) |
| FR-109 | M | M11 | Signoff reconciliations | API-MIG-024 | UI-MIG-05 | AC-109 AT-109 ; TS-055 | done | test_migration.py |
| FR-110 | M | M11 | Inspect reconciliations | API-MIG-020, API-MIG-022 | UI-MIG-05 | AC-110 AT-110 | done | test_migration.py |
| FR-111 | M | M12 | Verify events | API-AUD-004 | UI-AUD-01 | AC-111 AT-111 ; TS-056 | done | test_oversight.py; Events are written by the system; the database role cannot change them |
| FR-112 | M | M12 | Inspect events | API-AUD-001, API-AUD-003 | UI-AUD-01 | AC-112 AT-112 | done | test_foundation.py (every list) |
| FR-113 | M | M12 | Complete access reviews | API-AUD-009 | UI-AUD-02 | AC-113 AT-113 ; TS-057 | done | test_oversight.py |
| FR-114 | M | M12 | Inspect access reviews | API-AUD-005, API-AUD-007 | UI-AUD-02 | AC-114 AT-114 | done | test_foundation.py (every list) |
| FR-115 | M | M12 | Place holds | API-AUD-014 | UI-AUD-03 | AC-115 AT-115 ; TS-058 | done | test_oversight.py; Extra step: release |
| FR-116 | M | M12 | Inspect holds | API-AUD-010, API-AUD-012 | UI-AUD-03 | AC-116 AT-116 | done | test_foundation.py (every list) |
| FR-117 | M | M12 | Publish retention rules | API-AUD-019 | UI-AUD-04 | AC-117 AT-117 ; TS-059 | done | test_oversight.py |
| FR-118 | M | M12 | Inspect retention rules | API-AUD-015, API-AUD-017 | UI-AUD-04 | AC-118 AT-118 | done | test_foundation.py (every list) |
| FR-119 | M | M12 | Confirm disposals | API-AUD-023 | UI-AUD-05 | AC-119 AT-119 ; TS-060 | done | test_oversight.py |
| FR-120 | M | M12 | Inspect disposals | API-AUD-020, API-AUD-022 | UI-AUD-05 | AC-120 AT-120 | done | test_foundation.py (every list) |
| FR-121 | M | M13 | Jurisdictions | API-JUR-005, API-JUR-003 | UI-JUR-01 | AC-121 AT-121 ; TS-061 | done | test_policies.py |
| FR-122 | M | M13 | Jurisdictions · Scope | API-JUR-005, API-JUR-003 | UI-JUR-01 | AC-122 AT-122 ; TS-061 | done | test_policies.py |
| FR-123 | M | M13 | Policy versions | API-JUR-010, API-JUR-008 | UI-JUR-02 | AC-123 AT-123 ; TS-062 | done | test_policies.py |
| FR-124 | M | M13 | Policy versions · Continuity | API-JUR-010, API-JUR-008 | UI-JUR-02 | AC-124 AT-124 ; TS-062 | done | test_policies.py |
| FR-125 | M | M13 | Licence classes | API-JUR-015, API-JUR-013 | UI-JUR-03 | AC-125 AT-125 ; TS-063 | done | test_policies.py |
| FR-126 | M | M13 | Licence classes · Policy check | API-JUR-015, API-JUR-013 | UI-JUR-03 | AC-126 AT-126 ; TS-063 | done | test_policies.py |
| FR-127 | M | M13 | Territories | API-JUR-020, API-JUR-018 | UI-JUR-04 | AC-127 AT-127 ; TS-064 | done | test_policies.py |
| FR-128 | M | M13 | Territories · Validation | API-JUR-020, API-JUR-018 | UI-JUR-04 | AC-128 AT-128 ; TS-064 | done | test_policies.py |
| FR-129 | M | M13 | Case policies | API-JUR-025, API-JUR-023 | UI-JUR-05 | AC-129 AT-129 ; TS-065 | done | test_policies.py |
| FR-130 | M | M13 | Case policies · Audit | API-JUR-025, API-JUR-023 | UI-JUR-05 | AC-130 AT-130 ; TS-065 | done | test_policies.py; Extra step: recheck |
| FR-131 | M | M14 | Locale packs | API-LOC-005, API-LOC-003 | UI-LOC-01 | AC-131 AT-131 ; TS-066 | done | test_languages.py |
| FR-132 | M | M14 | Locale packs · Scope | API-LOC-005, API-LOC-003 | UI-LOC-01 | AC-132 AT-132 ; TS-066 | done | test_languages.py; Mirrored in the browser with an Arabic pack; order in PDF tested |
| FR-133 | M | M14 | Name forms | API-LOC-010, API-LOC-008 | UI-LOC-02 | AC-133 AT-133 ; TS-067 | done | test_languages.py |
| FR-134 | M | M14 | Name forms · Continuity | API-LOC-010, API-LOC-008 | UI-LOC-02 | AC-134 AT-134 ; TS-067 | done | test_languages.py |
| FR-135 | M | M14 | Format profiles | API-LOC-015, API-LOC-013 | UI-LOC-03 | AC-135 AT-135 ; TS-068 | done | test_languages.py |
| FR-136 | M | M14 | Format profiles · Policy check | API-LOC-015, API-LOC-013 | UI-LOC-03 | AC-136 AT-136 ; TS-068 | done | test_languages.py |
| FR-137 | M | M14 | Currency rules | API-LOC-020, API-LOC-018 | UI-LOC-04 | AC-137 AT-137 ; TS-069 | done | test_languages.py |
| FR-138 | M | M14 | Currency rules · Validation | API-LOC-020, API-LOC-018 | UI-LOC-04 | AC-138 AT-138 ; TS-069 | done | test_languages.py; test_documents.py ac138 (stored receipts) |
| FR-139 | M | M14 | Template reviews | API-LOC-025, API-LOC-023 | UI-LOC-05 | AC-139 AT-139 ; TS-070 | done | test_languages.py |
| FR-140 | M | M14 | Template reviews · Audit | API-LOC-025, API-LOC-023 | UI-LOC-05 | AC-140 AT-140 ; TS-070 | done | test_languages.py |
| FR-141 | M | M15 | Data policies | API-GOV-005, API-GOV-003 | UI-GOV-01 | AC-141 AT-141 ; TS-071 | done | test_privacy.py |
| FR-142 | M | M15 | Data policies · Scope | API-GOV-005, API-GOV-003 | UI-GOV-01 | AC-142 AT-142 ; TS-071 | done | test_privacy.py |
| FR-143 | M | M15 | Residency rules | API-GOV-010, API-GOV-008 | UI-GOV-02 | AC-143 AT-143 ; TS-072 | done | test_privacy.py |
| FR-144 | M | M15 | Residency rules · Continuity | API-GOV-010, API-GOV-008 | UI-GOV-02 | AC-144 AT-144 ; TS-072 | done | test_operations.py |
| FR-145 | M | M15 | Privacy cases | API-GOV-015, API-GOV-013 | UI-GOV-03 | AC-145 AT-145 ; TS-073 | done | test_privacy.py; One review action with the parameter step: verify, decide, deliver, close |
| FR-146 | M | M15 | Privacy cases · Policy check | API-GOV-015, API-GOV-013 | UI-GOV-03 | AC-146 AT-146 ; TS-073 | done | test_privacy.py |
| FR-147 | M | M15 | Disclosures | API-GOV-019, API-GOV-018 | UI-GOV-04 | AC-147 AT-147 ; TS-074 | done | test_privacy.py |
| FR-148 | M | M15 | Disclosures · Validation | API-GOV-019, API-GOV-018 | UI-GOV-04 | AC-148 AT-148 ; TS-074 | done | test_privacy.py |
| FR-149 | M | M15 | Erasure jobs | API-GOV-024, API-GOV-022 | UI-GOV-05 | AC-149 AT-149 ; TS-075 | done | test_privacy.py |
| FR-150 | M | M15 | Erasure jobs · Audit | API-GOV-024, API-GOV-022 | UI-GOV-05 | AC-150 AT-150 ; TS-075 | done | test_privacy.py |
| FR-151 | M | M16 | Identity providers | API-OPS-005, API-OPS-003 | UI-OPS-01 | AC-151 AT-151 ; TS-076 | done | test_operations.py; Extra step: disconnect; OpenID Connect with PKCE |
| FR-152 | M | M16 | Identity providers · Scope | API-OPS-005, API-OPS-003 | UI-OPS-01 | AC-152 AT-152 ; TS-076 | done | test_operations.py; Approvals need a second factor; a sign-in by the provider alone is not enough |
| FR-153 | M | M16 | Provisioning events | API-OPS-009, API-OPS-008 | UI-OPS-02 | AC-153 AT-153 ; TS-077 | done | test_operations.py |
| FR-154 | M | M16 | Provisioning events · Continuity | API-OPS-009, API-OPS-008 | UI-OPS-02 | AC-154 AT-154 ; TS-077 | done | test_operations.py |
| FR-155 | M | M16 | Service sites | API-OPS-014, API-OPS-012 | UI-OPS-03 | AC-155 AT-155 ; TS-078 | done | test_operations.py; Extra steps: report health, request promotion |
| FR-156 | M | M16 | Service sites · Policy check | API-OPS-014, API-OPS-012 | UI-OPS-03 | AC-156 AT-156 ; TS-078 | done | test_operations.py |
| FR-157 | M | M16 | Recovery runs | API-OPS-018, API-OPS-017 | UI-OPS-04 | AC-157 AT-157 ; TS-079 | done | test_operations.py |
| FR-158 | M | M16 | Recovery runs · Validation | API-OPS-018, API-OPS-017 | UI-OPS-04 | AC-158 AT-158 ; TS-079 | done | test_documents.py ac158 |
| FR-159 | M | M16 | Incident records | API-OPS-023, API-OPS-021 | UI-OPS-05 | AC-159 AT-159 ; TS-080 | done | test_operations.py; Extra steps: add note, close |
| FR-160 | M | M16 | Incident records · Audit | API-OPS-023, API-OPS-021 | UI-OPS-05 | AC-160 AT-160 ; TS-080 | done | test_operations.py |

## Notes on phase 1
- **The second administrator (SRS 10.3.1):** a grant for the whole authority needs independent approval, but a new authority has one administrator. While no other active person can approve grants, a grant of a role that approves grants works at once. The event `grants.without_second_person` records it. Every other role waits.

## Notes on phase 2
- **Districts (SEC-29):** a grant for a district or territory limits stores, their addresses, relocations and inspections, applications, evidence, submissions and case policies. Applicants and companies belong to the whole authority, because one person can have stores in several districts.
- **Old states:** phase 1 loaded records with VERIFIED or ACTIVE where the SRS says CHECKED, MATCHED or CONFIRMED. `app.prepare_db` renames them and adds the new columns.
- **For phase 3:** `submissions.submitted_by` is kept so that nobody reviews their own submission (SEC-30).

## Notes on phase 3
- **The approver has no right to create a decision** (role matrix: `rev` VA). Forwarding a recommendation therefore makes the open decision, and an approval makes the letter that waits for its number.
- **Every submitted revision goes on the review list by itself**, due after 10 business days (the SRS names no period). Applications submitted under phase 2 are added by housekeeping within a minute.
- **SEC-30:** nobody decides a case of which they submitted, created or reviewed any revision; the answer is 403 `SELF_APPROVAL`.
- **Findings** belong to the whole case. A mandatory finding of revision 1 still blocks revision 2 until its correction is confirmed.
- **Issue** checks the policy of today, the address, the place, the writer and the number series, then gives the number and seals the contents in one transaction. When anything fails, no number is used. A repeated request returns the first number.
- **Reserve a number** is for numbers used outside the program; issuing does not need it.
- **Replacement (FR-069):** a corrected letter is a new letter with a new number. The wrong one stays as SUPERSEDED.
- **Renewal, another owner or store (BR-REN-02):** allowed, but the reviewer gets a mandatory finding.
- **Renewal year (BR-REN-03):** the new year has to be later. A gap of more than one year is allowed and shown.
- **Succession (FR-079):** the old letter stays valid until the first day of the new licence year, also when the new letter is issued earlier. A verified letter of the old database keeps the state VERIFIED (SRS 16.3).
- **Imported letters** have the state IMPORTED (phase 1 wrote LEGACY; the update renames it). An approver verifies them against the paper register before a renewal can start from them.
- **Printing the letter and the print history (NFR-38)** came with phase 4 (M09).

## Notes on phase 4
- **A template is published only with a signed proof in every official language.** The proof is drawn with the real layout, the longest name and the longest address. A new font needs new proofs.
- **Layout C prints the pages of the old Access database (Appendix K), next to A and B.** Licence in Khmer and English side by side, the two formal requests, and receipts in two halves. Changed on purpose: the office name comes from the settings, spelling mistakes are corrected, the amount comes from the recorded payment, and the lunar date is a dotted line for the clerk. There is no logo. Khmer and English only. A published A is used before C, so retire A to print C.
- **RPT-20 and RPT-21 are not in the SRS catalogue.** They replace the two lists of licence holders that the office printed from Access. Because they hold names, telephone numbers and birth years, only roles that may see applicants get them (intake and approver). Imported letters are listed and marked as not verified. A letter that was renewed later stays in the list of its month; one that was replaced because of an error is listed under its corrected number only. The age is counted in the year of issue.
- **The district of an imported letter** is found through the keys that stand in the old letter. The old-report comparison uses the same places, as the joins of the old query did. Imported letters stay outside the totals of new and renewed licences.
- **A certificate is only a marked preview.** The original comes from a released print job. It can be opened again for 15 minutes, for example after a paper jam; afterwards the answer is 409 `ORIGINAL_PRINTED` and only marked copies are possible.
- **The program counts the copies that were released and opened.** It cannot see what a printer does with the PDF.
- **Reprints:** a reason is mandatory. The SRS gives the approval to the same right (`doc` M), so no second person is asked for.
- **Voided letter:** no original any more; its marked copy says that it is void.
- **Payments (FR-085):** an acknowledgement confirms the filing. Payment receipts are refused until `COLLECTIONS_ENABLED` is set after approval by finance.
- **What a month counts:** new letters and renewals by the day of issue in the time zone of the authority. A replacement letter is listed but not counted. A letter voided later stays counted in its month of issue; the void is listed in the month in which it took effect. Verified letters of the old database are listed as IMPORTED and not counted.
- **District (FR-093):** the one sealed in the letter, not the present address of the store. Letters without a known district have their own line.
- **Rank (FR-095):** by the key of the old database, otherwise by letter number, from the highest down.
- **Exports** can be fetched for 15 minutes and need a fresh code; housekeeping then removes the file. The frozen report stays.
- **Comparison with the old report** uses its old filter only to check the migration. The monthly totals never come from it.

## Quality requirements (NFR)
**met** = built and checked; **part** = the note says what is missing; **open** = not built or not tested; **office** = needs people, contracts or infrastructure outside the program.
Measured in December 2026 on one ordinary computer with Docker, 100,000 applicants and 500,000 letters.

| NFR | Status | How, or what is missing |
|---|---|---|
| NFR-01 | part | Index for the newest records of every list; queries over 500 ms are logged without their values. Lists 40 to 130 ms. A search for a part of a name or number takes about 550 ms and the last page of 500,000 letters 650 ms, above the 200 ms. No alert on slow queries |
| NFR-02, 45 | office | Service levels |
| NFR-03 | part | Updates only add columns and indexes, but the containers restart; there is no notice of maintenance |
| NFR-04 | part | Committed work is safe on the disk. No continuous WAL archive: when the disk is lost, up to 10 minutes are lost |
| NFR-05 | met | A backup every 10 minutes, below the 15 minutes |
| NFR-06 | part | `ops/restore.ps1`, a practice restore runs by itself. The quarterly drill is for the office |
| NFR-07 | met | `Idempotency-Key`, kept for 24 hours |
| NFR-08 | part | Messages are repeated up to 4 times and failures are shown. Other jobs run again with the next pass; failures are only in the log |
| NFR-09 | part | Files are in object storage, sessions in the database. The program runs as one process; more need a shared counter for sign-in attempts |
| NFR-10 | part | One package per layer instead of one per module; no import rules in a pipeline |
| NFR-11 | part | `app/services/upgrade.py` adds what is missing at every start, instead of Alembic scripts |
| NFR-12 | met | `/api/v1`, OpenAPI |
| NFR-13 | part | Automatic axe check of lists, panels and create forms of the main roles: no findings. No manual review |
| NFR-14 | open | Tested in Chromium only |
| NFR-15, 31 | met | Shaped with HarfBuzz and the bundled font Kantumruy Pro instead of Noto Sans Khmer |
| NFR-16 | part | No text without Khmer. **No native speaker has reviewed the Khmer** |
| NFR-17 | met | |
| NFR-18 | met | Fees `NUMERIC(18,4)`, `Decimal` in all calculations, no float columns |
| NFR-19 | met | |
| NFR-20 | met | `/health/live`, `/health/ready` |
| NFR-21 | part | 35 daily and 12 monthly database backups, second folder, all encrypted with AES-256. No WAL archive |
| NFR-22 | part | Images do not run as root. Some follow a tag instead of a fixed version. The MinIO image (`bitnamilegacy`) gets no updates any more; it answers only inside the Docker network |
| NFR-23, 24 | met | |
| NFR-25 | met | 50 staff at the same time, 1,000 searches, no error |
| NFR-26 | part | Exact number at peak load: p50 about 40 ms; p95 between 269 and 313 ms in four runs, so at the limit of 300 ms |
| NFR-27 | part | Normal issue far below 2 seconds. When 100 are issued at the same moment, p95 is 4.6 seconds |
| NFR-28 | met | 20,000 rows: CSV 0.7 s, Excel 2.7 s, PDF 33 s. Made in a thread of the program, others keep working |
| NFR-29 | met | 100 at the same moment: all succeeded. The index `uq_letter_number` does not allow a number twice |
| NFR-30 | part | Repeated requests give one certificate; not tested by stopping the process |
| NFR-32 | met | Reconciliation blocks the start |
| NFR-33 | office | Trial with 10 clerks |
| NFR-34 | met | |
| NFR-35 | open | PDF checked on the screen, not on a real printer |
| NFR-36, 48 | open | Pages are checked at 390 px and desktop width, not at 768 px and not with doubled labels |
| NFR-37, 38 | met | |
| NFR-39 | part | Practice restore and validation of a recovery run; the monthly drill is for the office |
| NFR-40 | part | Nothing needs the internet after installation; no trial of a whole day |
| NFR-41 | part | 94% line coverage of the phase 4 code; branch coverage not measured |
| NFR-42 | met | Row-level security, tests with two authorities |
| NFR-43, 44 | open | Ten authorities for 30 minutes and 20 network partitions were not simulated |
| NFR-46 | office | Regional drill |
| NFR-47 | part | Incidents and alerts exist. Nobody is paged until channels are set up in Settings > Messaging |
| NFR-49 | open | Not completed with the keyboard only |
| NFR-50 | met | Checked at 320 px, which equals 400% of 1280 |
| NFR-51 | met | Erasures are applied again at every start |
| NFR-52 | part | Limits of a month tested; not 12 months for two offices |

## Security requirements (SEC)
| SEC | Status | How, or what is missing |
|---|---|---|
| SEC-01 | met | Argon2id, 64 MiB, 3 passes |
| SEC-02 | part | EdDSA, 15 minutes, `kid`; the key before the last change still works. Changing it every 90 days is up to operations |
| SEC-03 | met | Renewal token only in an HttpOnly, SameSite=Strict cookie; 30 minutes idle, 12 hours in total |
| SEC-04 | met | Locked for 15 minutes after 5 failures; without the optional CAPTCHA |
| SEC-05, 06 | met | |
| SEC-07 | part | TLS 1.2 and 1.3, HSTS except on localhost. The certificate is self-made until the office installs its own |
| SEC-08 to 12 | met | Double-submit CSRF token, CSP with nonces |
| SEC-13 | part | Secrets in `.env`, made by `ops/setup.ps1`; no secrets manager |
| SEC-14 | part | Encrypted with AES-256 before they are written; own key in `.env`, of which the office keeps a copy elsewhere. The program does not ask for a second person before a restore |
| SEC-15 | part | By nginx for each address: sign-in 10 a minute, all else 1,200 a minute, because an office shares one address. Not for each user |
| SEC-16 | met | Unknown fields are refused |
| SEC-17 | met | Type by content, pictures drawn again, ClamAV |
| SEC-18 | part | Chained events, checked daily with an alert; no copy on write-once storage |
| SEC-19 | part | Alerts for locked accounts, a broken chain and data in a wrong region; other events are recorded without an alert |
| SEC-20, 21 | part | pip-audit, npm audit and Bandit were run by hand in December 2026; there is no build pipeline, SBOM or DAST. CVE-2026-137940 in Pillow has no corrected version yet |
| SEC-22 | office | Independent penetration test |
| SEC-23 | part | No root user, application role without ownership. File systems are not read-only |
| SEC-24 | part | No secrets in the log; how long it is kept is up to the office |
| SEC-25 | n/a | There are no customer links in this system |
| SEC-26, 27, 40 | met | Which law applies has to be confirmed (Appendix M) |
| SEC-28 to 32 | met | |
| SEC-33 | part | Identity numbers are encrypted with their own key. Disk encryption (BitLocker) is up to the office |
| SEC-34 to 39, 41 | met | SSO only tested with a simulated provider |

## Endpoints that differ from the SRS
383 of 393 exist. The 10 missing ones are `PATCH` on records that nobody may change by their nature: sessions, certificates, periods, district totals, monthly rows, exports, import batches, crosswalks, reconciliations and service sites.

## Decisions of the office
OD-01 to OD-17 (SRS Appendix M) are all still open.

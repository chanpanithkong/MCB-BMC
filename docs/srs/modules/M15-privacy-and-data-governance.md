# M15 Privacy and data governance — build brief

- **Required Capabilities:** data policies residency rules privacy cases disclosures erasure jobs
- **Depends on:** JUR, IAM
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-141 | M | Data policies | The system shall associate each collected field with an approved purpose, role scope and retention trigger. **Acceptance:** AC-141 (Section 22). **Trace:** Rules: BR-GOV-01; Tables: data_policies; API: API-GOV-005, API-GOV-003; UI: UI-GOV-01 |
| FR-142 | M | Data policies · Scope | The system shall block collection if a required field lacks an approved processing basis. **Acceptance:** AC-142 (Section 22). **Trace:** Rules: BR-GOV-01; Tables: data_policies; API: API-GOV-005, API-GOV-003; UI: UI-GOV-01 |
| FR-143 | M | Residency rules | The system shall apply approved location restrictions to primary storage, object copies, logs, queues and backups. **Acceptance:** AC-143 (Section 22). **Trace:** Rules: BR-GOV-02; Tables: residency_rules; API: API-GOV-010, API-GOV-008; UI: UI-GOV-02 |
| FR-144 | M | Residency rules · Continuity | The system shall reject failover to an unapproved region even during an outage. **Acceptance:** AC-144 (Section 22). **Trace:** Rules: BR-GOV-02; Tables: residency_rules; API: API-GOV-010, API-GOV-008; UI: UI-GOV-02 |
| FR-145 | M | Privacy cases | The system shall verify the requester and compute the review deadline using the approved local calendar. **Acceptance:** AC-145 (Section 22). **Trace:** Tables: privacy_cases; API: API-GOV-015, API-GOV-013; UI: UI-GOV-03 |
| FR-146 | M | Privacy cases · Policy check | The system shall preserve issued documents when a person requests correction of a spelling. **Acceptance:** AC-146 (Section 22). **Trace:** Tables: privacy_cases; API: API-GOV-015, API-GOV-013; UI: UI-GOV-03 |
| FR-147 | M | Disclosures | The system shall release only fields approved for the verified recipient through a short-lived grant. **Acceptance:** AC-147 (Section 22). **Trace:** Tables: disclosures; API: API-GOV-019, API-GOV-018; UI: UI-GOV-04 |
| FR-148 | M | Disclosures · Validation | The system shall prevent reuse of a consumed personal-data download link. **Acceptance:** AC-148 (Section 22). **Trace:** Tables: disclosures; API: API-GOV-019, API-GOV-018; UI: UI-GOV-04 |
| FR-149 | M | Erasure jobs | The system shall recheck the retention trigger and active holds immediately before deleting eligible personal data. **Acceptance:** AC-149 (Section 22). **Trace:** Tables: erasure_jobs; API: API-GOV-024, API-GOV-022; UI: UI-GOV-05 |
| FR-150 | M | Erasure jobs · Audit | The system shall reapply completed deletions when restoring a backup before opening access. **Acceptance:** AC-150 (Section 22). **Trace:** Tables: erasure_jobs; API: API-GOV-024, API-GOV-022; UI: UI-GOV-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-GOV-01 | Data policies | Associate each collected field with an approved purpose, role scope and retention trigger. | The unapproved field is absent from intake, API output and analytics. Escalate exceptions to the privacy officer. |
| BR-GOV-02 | Residency rules | Apply approved location restrictions to primary storage, object copies, logs, queues and backups. | The transfer stops before any object is written and an alert identifies the policy. Escalate exceptions to the privacy officer. |

## Database tables

### `data_policies`
_Data policies. Used to associate each collected field with an approved purpose, role scope and retention trigger. Module: M15 Privacy and data governance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| retention_trigger | TEXT | — | N | — | Event from which the approved period begins. |
| allowed_roles | JSONB | — | N | — | Roles eligible for this purpose. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for data policies. Reject foreign tenant references. |
| purpose_code | TEXT | IDX | N | — | Purpose code for data policies. Validate against the active profile. |
| field_scope | JSONB | — | N | — | Field scope for data policies. Validate against the active profile. |
| duration_days | INTEGER | — | N | — | Duration days for data policies. Validate against the active profile. |
| basis_ref | TEXT | — | N | — | Basis ref for data policies. Validate against the active profile. |

### `residency_rules`
_Residency rules. Used to apply approved location restrictions to primary storage, object copies, logs, queues and backups. Module: M15 Privacy and data governance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| effective_at | TIMESTAMPTZ | — | N | — | First permitted use of this rule. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for residency rules. Reject foreign tenant references. |
| dataset_type | TEXT | — | N | — | Dataset type for residency rules. Validate against the active profile. |
| allowed_regions | JSONB | — | N | — | Allowed regions for residency rules. Validate against the active profile. |
| provider_ref | TEXT | — | N | — | Provider ref for residency rules. Validate against the active profile. |

### `privacy_cases`
_Privacy cases. Used to verify the requester and compute the review deadline using the approved local calendar. Module: M15 Privacy and data governance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| review_state | TEXT | — | N | — | Received, verified, decided, delivered or closed. |
| reviewer_ref | UUID | — | Y | — | Assigned privacy reviewer. |
| customer_id | UUID | FK→customers | N | — | Customer id for privacy cases. Reject foreign tenant references. |
| request_type | TEXT | — | N | — | Request type for privacy cases. Validate against the active profile. |
| verified_at | TIMESTAMPTZ | IDX | Y | — | Verified at for privacy cases. Store UTC instant. |
| deadline_at | TIMESTAMPTZ | IDX | N | — | Deadline at for privacy cases. Store UTC instant. |
| decision_ref | TEXT | — | Y | — | Decision ref for privacy cases. Validate against the active profile. |

### `disclosures`
_Disclosures. Used to release only fields approved for the verified recipient through a short-lived grant. Module: M15 Privacy and data governance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| consumed_at | TIMESTAMPTZ | — | Y | — | Null until the first successful retrieval. |
| privacy_case_id | UUID | FK→privacy_cases | N | — | Privacy case id for disclosures. Reject foreign tenant references. |
| purpose_code | TEXT | IDX | N | — | Purpose code for disclosures. Validate against the active profile. |
| recipient_ref | TEXT | — | N | — | Recipient ref for disclosures. Validate against the active profile. |
| manifest_digest | TEXT | — | N | — | Manifest digest for disclosures. Validate against the active profile. |
| expires_at | TIMESTAMPTZ | IDX | N | — | Expires at for disclosures. Store UTC instant. |

### `erasure_jobs`
_Erasure jobs. Used to recheck the retention trigger and active holds immediately before deleting eligible personal data. Module: M15 Privacy and data governance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| privacy_case_id | UUID | FK→privacy_cases | N | — | Privacy case id for erasure jobs. Reject foreign tenant references. |
| hold_id | UUID | FK→holds | Y | — | Hold id for erasure jobs. Reject foreign tenant references. |
| scheduled_at | TIMESTAMPTZ | IDX | N | — | Scheduled at for erasure jobs. Store UTC instant. |
| outcome | TEXT | — | Y | — | Outcome for erasure jobs. Validate against the active profile. |
| proof_ref | TEXT | — | Y | — | Proof ref for erasure jobs. Validate against the active profile. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-GOV-001 | GET | /api/v1/data-policies | List data policies (paged, filtered, sorted, scoped). | gov.data_policies:V | Query: page, page_size, sort, filter, q → 200 Page[DataPolicieListItem]; 401/403/422. |
| API-GOV-002 | POST | /api/v1/data-policies | Create data policies (draft for documents). | gov.data_policies:C | DataPolicieCreate → 201 DataPolicieRead; 409 DUPLICATE_*, 422. |
| API-GOV-003 | GET | /api/v1/data-policies/{id} | Get one data policies with lines and links. | gov.data_policies:V | → 200 DataPolicieRead; 404. |
| API-GOV-004 | PATCH | /api/v1/data-policies/{id} | Update data policies (draft/editable fields only). | gov.data_policies:U | DataPolicieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-005 | POST | /api/v1/data-policies/{id}/publish | Publish action on data policies. | gov.data_policies:M | PublishRequest (row_version, parameters) → 200 DataPolicieRead; 409 INVALID_STATE, 422. |
| API-GOV-006 | GET | /api/v1/residency-rules | List residency rules (paged, filtered, sorted, scoped). | gov.residency_rules:V | Query: page, page_size, sort, filter, q → 200 Page[ResidencyRuleListItem]; 401/403/422. |
| API-GOV-007 | POST | /api/v1/residency-rules | Create residency rules (draft for documents). | gov.residency_rules:C | ResidencyRuleCreate → 201 ResidencyRuleRead; 409 DUPLICATE_*, 422. |
| API-GOV-008 | GET | /api/v1/residency-rules/{id} | Get one residency rules with lines and links. | gov.residency_rules:V | → 200 ResidencyRuleRead; 404. |
| API-GOV-009 | PATCH | /api/v1/residency-rules/{id} | Update residency rules (draft/editable fields only). | gov.residency_rules:U | ResidencyRuleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-010 | POST | /api/v1/residency-rules/{id}/enforce | Enforce action on residency rules. | gov.residency_rules:M | EnforceRequest (row_version, parameters) → 200 ResidencyRuleRead; 409 INVALID_STATE, 422. |
| API-GOV-011 | GET | /api/v1/privacy-cases | List privacy cases (paged, filtered, sorted, scoped). | gov.privacy_cases:V | Query: page, page_size, sort, filter, q → 200 Page[PrivacyCaseListItem]; 401/403/422. |
| API-GOV-012 | POST | /api/v1/privacy-cases | Create privacy cases (draft for documents). | gov.privacy_cases:C | PrivacyCaseCreate → 201 PrivacyCaseRead; 409 DUPLICATE_*, 422. |
| API-GOV-013 | GET | /api/v1/privacy-cases/{id} | Get one privacy cases with lines and links. | gov.privacy_cases:V | → 200 PrivacyCaseRead; 404. |
| API-GOV-014 | PATCH | /api/v1/privacy-cases/{id} | Update privacy cases (draft/editable fields only). | gov.privacy_cases:U | PrivacyCaseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-015 | POST | /api/v1/privacy-cases/{id}/review | Review action on privacy cases. | gov.privacy_cases:M | ReviewRequest (row_version, parameters) → 200 PrivacyCaseRead; 409 INVALID_STATE, 422. |
| API-GOV-016 | GET | /api/v1/disclosures | List disclosures (paged, filtered, sorted, scoped). | gov.disclosures:V | Query: page, page_size, sort, filter, q → 200 Page[DisclosureListItem]; 401/403/422. |
| API-GOV-017 | POST | /api/v1/disclosures | Create disclosures (draft for documents). | gov.disclosures:C | DisclosureCreate → 201 DisclosureRead; 409 DUPLICATE_*, 422. |
| API-GOV-018 | GET | /api/v1/disclosures/{id} | Get one disclosures with lines and links. | gov.disclosures:V | → 200 DisclosureRead; 404. |
| API-GOV-019 | POST | /api/v1/disclosures/{id}/release-data | Release data action on disclosures. | gov.disclosures:A | ReleaseDataRequest (row_version, parameters) → 200 DisclosureRead; 409 INVALID_STATE, 422. |
| API-GOV-020 | GET | /api/v1/erasure-jobs | List erasure jobs (paged, filtered, sorted, scoped). | gov.erasure_jobs:V | Query: page, page_size, sort, filter, q → 200 Page[ErasureJobListItem]; 401/403/422. |
| API-GOV-021 | POST | /api/v1/erasure-jobs | Create erasure jobs (draft for documents). | gov.erasure_jobs:C | ErasureJobCreate → 201 ErasureJobRead; 409 DUPLICATE_*, 422. |
| API-GOV-022 | GET | /api/v1/erasure-jobs/{id} | Get one erasure jobs with lines and links. | gov.erasure_jobs:V | → 200 ErasureJobRead; 404. |
| API-GOV-023 | PATCH | /api/v1/erasure-jobs/{id} | Update erasure jobs (draft/editable fields only). | gov.erasure_jobs:U | ErasureJobUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-024 | POST | /api/v1/erasure-jobs/{id}/execute | Execute action on erasure jobs. | gov.erasure_jobs:M | ExecuteRequest (row_version, parameters) → 200 ErasureJobRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-GOV-01 | Privacy and data governance › Data policies | /data-policies | Associate each collected field with an approved purpose, role scope and retention trigger. | Scope and revision header. Show jurisdictions, purpose code, field scope, duration days, basis ref. | Publish the field list and inspect the intake schema. Show the recorded outcome. | gov.data_policies: API-GOV-001–005 |
| UI-GOV-02 | Privacy and data governance › Residency rules | /residency-rules | Apply approved location restrictions to primary storage, object copies, logs, queues and backups. | Scope and revision header. Show jurisdictions, dataset type, allowed regions, provider ref. | Route one case backup to R2 during a recovery test. Show the recorded outcome. | gov.residency_rules: API-GOV-006–010 |
| UI-GOV-03 | Privacy and data governance › Privacy cases | /privacy-cases | Verify the requester and compute the review deadline using the approved local calendar. | Scope and revision header. Show customers, request type, verified at, deadline at, decision ref. | Open a verified request that Friday and count from the next business day. Show the recorded outcome. | gov.privacy_cases: API-GOV-011–015 |
| UI-GOV-04 | Privacy and data governance › Disclosures | /disclosures | Release only fields approved for the verified recipient through a short-lived grant. | Scope and revision header. Show privacy cases, purpose code, recipient ref, manifest digest, expires at. | Build the applicant copy and inspect the field manifest. Show the recorded outcome. | gov.disclosures: API-GOV-016–019 |
| UI-GOV-05 | Privacy and data governance › Erasure jobs | /erasure-jobs | Recheck the retention trigger and active holds immediately before deleting eligible personal data. | Scope and revision header. Show privacy cases, holds, scheduled at, outcome, proof ref. | Execute the approved job and compare the deletion manifest. Show the recorded outcome. | gov.erasure_jobs: API-GOV-020–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-141 | Data policies | FR-141; BR-GOV-01 | The unapproved field is absent from intake, API output and analytics. |
| AC-142 | Data policies · Scope | FR-142; BR-GOV-01 | A mandatory unapproved identifier blocks activation of the affected profile. |
| AC-143 | Residency rules | FR-143; BR-GOV-02 | The transfer stops before any object is written and an alert identifies the policy. |
| AC-144 | Residency rules · Continuity | FR-144; BR-GOV-02 | With only R2 reachable, the affected service remains unavailable and records the reason. |
| AC-145 | Privacy cases | FR-145 | The deadline is Wednesday 10 March in the authority zone. |
| AC-146 | Privacy cases · Policy check | FR-146 | One amendment links to the original and the original digest remains unchanged. |
| AC-147 | Disclosures | FR-147 | No witness identity or contact field leaves the authority. |
| AC-148 | Disclosures · Validation | FR-148 | A second retrieval returns 410 and adds a denied event. |
| AC-149 | Erasure jobs | FR-149 | One item is removed and one is deferred with a hold reference. |
| AC-150 | Erasure jobs · Audit | FR-150 | A restored deleted identifier is absent from the first user search. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-141 | Data policies | 1 | BR-GOV-01 | data_policies | API-GOV-005, API-GOV-003 | UI-GOV-01 | AC-141 | AT-141 ; TS-071 |
| FR-142 | Data policies · Scope | 1 | BR-GOV-01 | data_policies | API-GOV-005, API-GOV-003 | UI-GOV-01 | AC-142 | AT-142 ; TS-071 |
| FR-143 | Residency rules | 1 | BR-GOV-02 | residency_rules | API-GOV-010, API-GOV-008 | UI-GOV-02 | AC-143 | AT-143 ; TS-072 |
| FR-144 | Residency rules · Continuity | 1 | BR-GOV-02 | residency_rules | API-GOV-010, API-GOV-008 | UI-GOV-02 | AC-144 | AT-144 ; TS-072 |
| FR-145 | Privacy cases | 1 | — | privacy_cases | API-GOV-015, API-GOV-013 | UI-GOV-03 | AC-145 | AT-145 ; TS-073 |
| FR-146 | Privacy cases · Policy check | 1 | — | privacy_cases | API-GOV-015, API-GOV-013 | UI-GOV-03 | AC-146 | AT-146 ; TS-073 |
| FR-147 | Disclosures | 1 | — | disclosures | API-GOV-019, API-GOV-018 | UI-GOV-04 | AC-147 | AT-147 ; TS-074 |
| FR-148 | Disclosures · Validation | 1 | — | disclosures | API-GOV-019, API-GOV-018 | UI-GOV-04 | AC-148 | AT-148 ; TS-074 |
| FR-149 | Erasure jobs | 1 | — | erasure_jobs | API-GOV-024, API-GOV-022 | UI-GOV-05 | AC-149 | AT-149 ; TS-075 |
| FR-150 | Erasure jobs · Audit | 1 | — | erasure_jobs | API-GOV-024, API-GOV-022 | UI-GOV-05 | AC-150 | AT-150 ; TS-075 |

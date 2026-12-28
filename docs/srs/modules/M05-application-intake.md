# M05 Application intake — build brief

- **Required Capabilities:** operation years, applications, requirements, evidence, submissions
- **Depends on:** SIT
- **Phase:** 2
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-041 | M | Open operation years | The system shall reject overlapping submission windows for the same licence year. **Acceptance:** AC-041 (Section 22). **Trace:** Rules: BR-APP-01; Tables: operation_years; API: API-APP-005; UI: UI-APP-01 |
| FR-042 | M | Inspect operation years | The system shall let the intake clerk locate operation years by record reference and inspect tenants, year value, opens on, closes on within the authorized scope. **Acceptance:** AC-042 (Section 22). **Trace:** Tables: operation_years; API: API-APP-001, API-APP-003; UI: UI-APP-01 |
| FR-043 | M | Submit applications | The system shall require an open year and a store belonging to the applicant. **Acceptance:** AC-043 (Section 22). **Trace:** Rules: BR-APP-02; Tables: applications; API: API-APP-010; UI: UI-APP-02 |
| FR-044 | M | Inspect applications | The system shall let the intake clerk locate applications by record reference and inspect customers, stores, operation years, request kind, submitted at within the authorized scope. **Acceptance:** AC-044 (Section 22). **Trace:** Tables: applications; API: API-APP-006, API-APP-008; UI: UI-APP-02 |
| FR-045 | M | Publish requirements | The system shall version separate new and renewal checklists. **Acceptance:** AC-045 (Section 22). **Trace:** Rules: BR-APP-03; Tables: requirements; API: API-APP-015; UI: UI-APP-03 |
| FR-046 | M | Inspect requirements | The system shall let the intake clerk locate requirements by record reference and inspect operation years, request kind, item code within the authorized scope. **Acceptance:** AC-046 (Section 22). **Trace:** Tables: requirements; API: API-APP-011, API-APP-013; UI: UI-APP-03 |
| FR-047 | M | Accept evidence | The system shall bind a clean attachment to exactly one checklist position. **Acceptance:** AC-047 (Section 22). **Trace:** Tables: evidence; API: API-APP-020; UI: UI-APP-04 |
| FR-048 | M | Inspect evidence | The system shall let the intake clerk locate evidence by record reference and inspect applications, requirements, object key, digest within the authorized scope. **Acceptance:** AC-048 (Section 22). **Trace:** Tables: evidence; API: API-APP-016, API-APP-018; UI: UI-APP-04 |
| FR-049 | M | Freeze submissions | The system shall capture the submitted revision and prevent subsequent edits to it. **Acceptance:** AC-049 (Section 22). **Trace:** Tables: submissions; API: API-APP-024; UI: UI-APP-05 |
| FR-050 | M | Inspect submissions | The system shall let the intake clerk locate submissions by record reference and inspect applications, revision no, submitted by within the authorized scope. **Acceptance:** AC-050 (Section 22). **Trace:** Tables: submissions; API: API-APP-021, API-APP-023; UI: UI-APP-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-APP-01 | Operation Years | Reject overlapping submission windows for the same licence year. | Intake clerk records any exception. A second open 2027 window fails. |
| BR-APP-02 | Applications | Require an open year and a store belonging to the applicant. | Intake clerk records any exception. Store S2 owned by another person returns 422. |
| BR-APP-03 | Requirements | Version separate new and renewal checklists. | Intake clerk records any exception. A prior letter is required only on the renewal list. |

## Database tables

### `operation_years`
_Operation years used to reject overlapping submission windows for the same licence year. Module: M05 Application intake. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for operation years. Enforce the same authority on both sides. |
| year_value | TEXT | — | N | — | Year value for operation years. Preserve source formatting. |
| opens_on | DATE | — | N | — | Opens on for operation years. Validate before commit. |
| closes_on | DATE | — | N | — | Closes on for operation years. Validate before commit. |

### `applications`
_Applications used to require an open year and a store belonging to the applicant. Module: M05 Application intake. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": id UUID PK, tenant_id RLS, status, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for applications. Enforce the same authority on both sides. |
| store_id | UUID | FK→stores | N | — | Store id for applications. Enforce the same authority on both sides. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for applications. Enforce the same authority on both sides. |
| request_kind | TEXT | — | N | — | Request kind for applications. Preserve source formatting. |
| submitted_at | TIMESTAMPTZ | — | Y | — | Submitted at for applications. Validate before commit. |

### `requirements`
_Requirements used to version separate new and renewal checklists. Module: M05 Application intake. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for requirements. Enforce the same authority on both sides. |
| request_kind | TEXT | — | N | — | Request kind for requirements. Preserve source formatting. |
| item_code | TEXT | IDX | N | — | Item code for requirements. Preserve source formatting. |

### `evidence`
_Evidence used to bind a clean attachment to exactly one checklist position. Module: M05 Application intake. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| application_id | UUID | FK→applications | N | — | Application id for evidence. Enforce the same authority on both sides. |
| requirement_id | UUID | FK→requirements | N | — | Requirement id for evidence. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for evidence. Preserve source formatting. |
| digest | TEXT | — | N | — | Digest for evidence. Preserve source formatting. |

### `submissions`
_Submissions used to capture the submitted revision and prevent subsequent edits to it. Module: M05 Application intake. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| application_id | UUID | FK→applications | N | — | Application id for submissions. Enforce the same authority on both sides. |
| revision_no | INTEGER | IDX | N | — | Revision no for submissions. Validate before commit. |
| submitted_by | TEXT | — | N | — | Submitted by for submissions. Preserve source formatting. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| applications | M05 Application intake | draft → submitted → reviewed → approved → issued; submitted → returned → submitted; reviewed → refused |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-APP-001 | GET | /api/v1/operation-years | List operation years (paged, filtered, sorted, scoped). | app.operation_years:V | Query: page, page_size, sort, filter, q → 200 Page[OperationYearListItem]; 401/403/422. |
| API-APP-002 | POST | /api/v1/operation-years | Create operation years (draft for documents). | app.operation_years:C | OperationYearCreate → 201 OperationYearRead; 409 DUPLICATE_*, 422. |
| API-APP-003 | GET | /api/v1/operation-years/{id} | Get one operation years with lines and links. | app.operation_years:V | → 200 OperationYearRead; 404. |
| API-APP-004 | PATCH | /api/v1/operation-years/{id} | Update operation years (draft/editable fields only). | app.operation_years:U | OperationYearUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-005 | POST | /api/v1/operation-years/{id}/open | Open action on operation years. | app.operation_years:M | OpenRequest (row_version, parameters) → 200 OperationYearRead; 409 INVALID_STATE, 422. |
| API-APP-006 | GET | /api/v1/applications | List applications (paged, filtered, sorted, scoped). | app.applications:V | Query: page, page_size, sort, filter, q → 200 Page[ApplicationListItem]; 401/403/422. |
| API-APP-007 | POST | /api/v1/applications | Create applications (draft for documents). | app.applications:C | ApplicationCreate → 201 ApplicationRead; 409 DUPLICATE_*, 422. |
| API-APP-008 | GET | /api/v1/applications/{id} | Get one applications with lines and links. | app.applications:V | → 200 ApplicationRead; 404. |
| API-APP-009 | PATCH | /api/v1/applications/{id} | Update applications (draft/editable fields only). | app.applications:U | ApplicationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-010 | POST | /api/v1/applications/{id}/submit | Submit action on applications. | app.applications:M | SubmitRequest (row_version, parameters) → 200 ApplicationRead; 409 INVALID_STATE, 422. |
| API-APP-011 | GET | /api/v1/requirements | List requirements (paged, filtered, sorted, scoped). | app.requirements:V | Query: page, page_size, sort, filter, q → 200 Page[RequirementListItem]; 401/403/422. |
| API-APP-012 | POST | /api/v1/requirements | Create requirements (draft for documents). | app.requirements:C | RequirementCreate → 201 RequirementRead; 409 DUPLICATE_*, 422. |
| API-APP-013 | GET | /api/v1/requirements/{id} | Get one requirements with lines and links. | app.requirements:V | → 200 RequirementRead; 404. |
| API-APP-014 | PATCH | /api/v1/requirements/{id} | Update requirements (draft/editable fields only). | app.requirements:U | RequirementUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-015 | POST | /api/v1/requirements/{id}/publish | Publish action on requirements. | app.requirements:M | PublishRequest (row_version, parameters) → 200 RequirementRead; 409 INVALID_STATE, 422. |
| API-APP-016 | GET | /api/v1/evidence | List evidence (paged, filtered, sorted, scoped). | app.evidence:V | Query: page, page_size, sort, filter, q → 200 Page[EvidenceListItem]; 401/403/422. |
| API-APP-017 | POST | /api/v1/evidence | Create evidence (draft for documents). | app.evidence:C | EvidenceCreate → 201 EvidenceRead; 409 DUPLICATE_*, 422. |
| API-APP-018 | GET | /api/v1/evidence/{id} | Get one evidence with lines and links. | app.evidence:V | → 200 EvidenceRead; 404. |
| API-APP-019 | PATCH | /api/v1/evidence/{id} | Update evidence (draft/editable fields only). | app.evidence:U | EvidenceUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-020 | POST | /api/v1/evidence/{id}/accept | Accept action on evidence. | app.evidence:M | AcceptRequest (row_version, parameters) → 200 EvidenceRead; 409 INVALID_STATE, 422. |
| API-APP-021 | GET | /api/v1/submissions | List submissions (paged, filtered, sorted, scoped). | app.submissions:V | Query: page, page_size, sort, filter, q → 200 Page[SubmissionListItem]; 401/403/422. |
| API-APP-022 | POST | /api/v1/submissions | Create submissions (draft for documents). | app.submissions:C | SubmissionCreate → 201 SubmissionRead; 409 DUPLICATE_*, 422. |
| API-APP-023 | GET | /api/v1/submissions/{id} | Get one submissions with lines and links. | app.submissions:V | → 200 SubmissionRead; 404. |
| API-APP-024 | POST | /api/v1/submissions/{id}/freeze | Freeze action on submissions. | app.submissions:M | FreezeRequest (row_version, parameters) → 200 SubmissionRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-APP-01 | Application intake › Operation Years | /operation-years | Reject overlapping submission windows for the same licence year. | Filterable list with detail drawer. Show tenants, year value, opens on, closes on. | Search, inspect, open | app.operation_years: API-APP-001–005 |
| UI-APP-02 | Application intake › Applications | /applications | Require an open year and a store belonging to the applicant. | Filterable list with detail drawer. Show customers, stores, operation years, request kind, submitted at. | Search, inspect, submit | app.applications: API-APP-006–010 |
| UI-APP-03 | Application intake › Requirements | /requirements | Version separate new and renewal checklists. | Filterable list with detail drawer. Show operation years, request kind, item code. | Search, inspect, publish | app.requirements: API-APP-011–015 |
| UI-APP-04 | Application intake › Evidence | /evidence | Bind a clean attachment to exactly one checklist position. | Filterable list with detail drawer. Show applications, requirements, object key, digest. | Search, inspect, accept | app.evidence: API-APP-016–020 |
| UI-APP-05 | Application intake › Submissions | /submissions | Capture the submitted revision and prevent subsequent edits to it. | Filterable list with detail drawer. Show applications, revision no, submitted by. | Search, inspect, freeze | app.submissions: API-APP-021–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-041 | Open operation years | FR-041; BR-APP-01 | A second open 2027 window fails. |
| AC-042 | Inspect operation years | FR-042 | Given two operation years records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-043 | Submit applications | FR-043; BR-APP-02 | Store S2 owned by another person returns 422. |
| AC-044 | Inspect applications | FR-044 | Given two applications records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-045 | Publish requirements | FR-045; BR-APP-03 | A prior letter is required only on the renewal list. |
| AC-046 | Inspect requirements | FR-046 | Given two requirements records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-047 | Accept evidence | FR-047 | A rejected file leaves the position outstanding. |
| AC-048 | Inspect evidence | FR-048 | Given two evidence records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-049 | Freeze submissions | FR-049 | Correcting revision 1 creates revision 2. |
| AC-050 | Inspect submissions | FR-050 | Given two submissions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-041 | Open operation years | 2 | BR-APP-01 | operation_years | API-APP-005 | UI-APP-01 | AC-041 | AT-041 ; TS-021 |
| FR-042 | Inspect operation years | 2 | — | operation_years | API-APP-001, API-APP-003 | UI-APP-01 | AC-042 | AT-042 |
| FR-043 | Submit applications | 2 | BR-APP-02 | applications | API-APP-010 | UI-APP-02 | AC-043 | AT-043 ; TS-022 |
| FR-044 | Inspect applications | 2 | — | applications | API-APP-006, API-APP-008 | UI-APP-02 | AC-044 | AT-044 |
| FR-045 | Publish requirements | 2 | BR-APP-03 | requirements | API-APP-015 | UI-APP-03 | AC-045 | AT-045 ; TS-023 |
| FR-046 | Inspect requirements | 2 | — | requirements | API-APP-011, API-APP-013 | UI-APP-03 | AC-046 | AT-046 |
| FR-047 | Accept evidence | 2 | — | evidence | API-APP-020 | UI-APP-04 | AC-047 | AT-047 ; TS-024 |
| FR-048 | Inspect evidence | 2 | — | evidence | API-APP-016, API-APP-018 | UI-APP-04 | AC-048 | AT-048 |
| FR-049 | Freeze submissions | 2 | — | submissions | API-APP-024 | UI-APP-05 | AC-049 | AT-049 ; TS-025 |
| FR-050 | Inspect submissions | 2 | — | submissions | API-APP-021, API-APP-023 | UI-APP-05 | AC-050 | AT-050 |

# M06 Case review — build brief

- **Required Capabilities:** assignments, findings, corrections, recommendations, decisions
- **Depends on:** APP
- **Phase:** 3
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-051 | M | Claim assignments | The system shall allow only one active reviewer for a revision. **Acceptance:** AC-051 (Section 22). **Trace:** Rules: BR-REV-01; Tables: assignments; API: API-REV-005; UI: UI-REV-01 |
| FR-052 | M | Inspect assignments | The system shall let the reviewer locate assignments by record reference and inspect submissions, users, due on within the authorized scope. **Acceptance:** AC-052 (Section 22). **Trace:** Tables: assignments; API: API-REV-001, API-REV-003; UI: UI-REV-01 |
| FR-053 | M | Raise findings | The system shall block recommendation while any mandatory defect is open. **Acceptance:** AC-053 (Section 22). **Trace:** Rules: BR-REV-02; Tables: findings; API: API-REV-010; UI: UI-REV-02 |
| FR-054 | M | Inspect findings | The system shall let the reviewer locate findings by record reference and inspect assignments, item code, severity, note within the authorized scope. **Acceptance:** AC-054 (Section 22). **Trace:** Tables: findings; API: API-REV-006, API-REV-008; UI: UI-REV-02 |
| FR-055 | M | Close corrections | The system shall require a response and a reviewer confirmation for each defect. **Acceptance:** AC-055 (Section 22). **Trace:** Rules: BR-REV-03; Tables: corrections; API: API-REV-015; UI: UI-REV-03 |
| FR-056 | M | Inspect corrections | The system shall let the reviewer locate corrections by record reference and inspect findings, response, resolved at within the authorized scope. **Acceptance:** AC-056 (Section 22). **Trace:** Tables: corrections; API: API-REV-011, API-REV-013; UI: UI-REV-03 |
| FR-057 | M | Forward recommendations | The system shall bind the recommendation to the exact examined revision. **Acceptance:** AC-057 (Section 22). **Trace:** Tables: recommendations; API: API-REV-020; UI: UI-REV-04 |
| FR-058 | M | Inspect recommendations | The system shall let the reviewer locate recommendations by record reference and inspect assignments, outcome, rationale within the authorized scope. **Acceptance:** AC-058 (Section 22). **Trace:** Tables: recommendations; API: API-REV-016, API-REV-018; UI: UI-REV-04 |
| FR-059 | M | Authorize decisions | The system shall require an independent approver and a reason for refusal. **Acceptance:** AC-059 (Section 22). **Trace:** Tables: decisions; API: API-REV-024; UI: UI-REV-05 |
| FR-060 | M | Inspect decisions | The system shall let the reviewer locate decisions by record reference and inspect recommendations, users, outcome, reason, decided at within the authorized scope. **Acceptance:** AC-060 (Section 22). **Trace:** Tables: decisions; API: API-REV-021, API-REV-023; UI: UI-REV-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-REV-01 | Assignments | Allow only one active reviewer for a revision. | Reviewer records any exception. Two simultaneous claims produce one winner. |
| BR-REV-02 | Findings | Block recommendation while any mandatory defect is open. | Reviewer records any exception. One unresolved stall mismatch blocks clearance. |
| BR-REV-03 | Corrections | Require a response and a reviewer confirmation for each defect. | Reviewer records any exception. A blank response leaves the finding open. |

## Database tables

### `assignments`
_Assignments used to allow only one active reviewer for a revision. Module: M06 Case review. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| submission_id | UUID | FK→submissions | N | — | Submission id for assignments. Enforce the same authority on both sides. |
| user_id | UUID | FK→users | N | — | User id for assignments. Enforce the same authority on both sides. |
| due_on | DATE | — | N | — | Due on for assignments. Validate before commit. |

### `findings`
_Findings used to block recommendation while any mandatory defect is open. Module: M06 Case review. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| assignment_id | UUID | FK→assignments | N | — | Assignment id for findings. Enforce the same authority on both sides. |
| item_code | TEXT | IDX | N | — | Item code for findings. Preserve source formatting. |
| severity | TEXT | — | N | — | Severity for findings. Preserve source formatting. |
| note | TEXT | — | N | — | Note for findings. Preserve source formatting. |

### `corrections`
_Corrections used to require a response and a reviewer confirmation for each defect. Module: M06 Case review. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| finding_id | UUID | FK→findings | N | — | Finding id for corrections. Enforce the same authority on both sides. |
| response | TEXT | — | N | — | Response for corrections. Preserve source formatting. |
| resolved_at | TIMESTAMPTZ | — | Y | — | Resolved at for corrections. Validate before commit. |

### `recommendations`
_Recommendations used to bind the recommendation to the exact examined revision. Module: M06 Case review. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| assignment_id | UUID | FK→assignments | N | — | Assignment id for recommendations. Enforce the same authority on both sides. |
| outcome | TEXT | — | N | — | Outcome for recommendations. Preserve source formatting. |
| rationale | TEXT | — | N | — | Rationale for recommendations. Preserve source formatting. |

### `decisions`
_Decisions used to require an independent approver and a reason for refusal. Module: M06 Case review. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| recommendation_id | UUID | FK→recommendations | N | — | Recommendation id for decisions. Enforce the same authority on both sides. |
| user_id | UUID | FK→users | N | — | User id for decisions. Enforce the same authority on both sides. |
| outcome | TEXT | — | N | — | Outcome for decisions. Preserve source formatting. |
| reason | TEXT | — | N | — | Reason for decisions. Preserve source formatting. |
| decided_at | TIMESTAMPTZ | — | N | — | Decided at for decisions. Validate before commit. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-REV-001 | GET | /api/v1/assignments | List assignments (paged, filtered, sorted, scoped). | rev.assignments:V | Query: page, page_size, sort, filter, q → 200 Page[AssignmentListItem]; 401/403/422. |
| API-REV-002 | POST | /api/v1/assignments | Create assignments (draft for documents). | rev.assignments:C | AssignmentCreate → 201 AssignmentRead; 409 DUPLICATE_*, 422. |
| API-REV-003 | GET | /api/v1/assignments/{id} | Get one assignments with lines and links. | rev.assignments:V | → 200 AssignmentRead; 404. |
| API-REV-004 | PATCH | /api/v1/assignments/{id} | Update assignments (draft/editable fields only). | rev.assignments:U | AssignmentUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-005 | POST | /api/v1/assignments/{id}/claim | Claim action on assignments. | rev.assignments:M | ClaimRequest (row_version, parameters) → 200 AssignmentRead; 409 INVALID_STATE, 422. |
| API-REV-006 | GET | /api/v1/findings | List findings (paged, filtered, sorted, scoped). | rev.findings:V | Query: page, page_size, sort, filter, q → 200 Page[FindingListItem]; 401/403/422. |
| API-REV-007 | POST | /api/v1/findings | Create findings (draft for documents). | rev.findings:C | FindingCreate → 201 FindingRead; 409 DUPLICATE_*, 422. |
| API-REV-008 | GET | /api/v1/findings/{id} | Get one findings with lines and links. | rev.findings:V | → 200 FindingRead; 404. |
| API-REV-009 | PATCH | /api/v1/findings/{id} | Update findings (draft/editable fields only). | rev.findings:U | FindingUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-010 | POST | /api/v1/findings/{id}/raise | Raise action on findings. | rev.findings:M | RaiseRequest (row_version, parameters) → 200 FindingRead; 409 INVALID_STATE, 422. |
| API-REV-011 | GET | /api/v1/corrections | List corrections (paged, filtered, sorted, scoped). | rev.corrections:V | Query: page, page_size, sort, filter, q → 200 Page[CorrectionListItem]; 401/403/422. |
| API-REV-012 | POST | /api/v1/corrections | Create corrections (draft for documents). | rev.corrections:C | CorrectionCreate → 201 CorrectionRead; 409 DUPLICATE_*, 422. |
| API-REV-013 | GET | /api/v1/corrections/{id} | Get one corrections with lines and links. | rev.corrections:V | → 200 CorrectionRead; 404. |
| API-REV-014 | PATCH | /api/v1/corrections/{id} | Update corrections (draft/editable fields only). | rev.corrections:U | CorrectionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-015 | POST | /api/v1/corrections/{id}/close | Close action on corrections. | rev.corrections:M | CloseRequest (row_version, parameters) → 200 CorrectionRead; 409 INVALID_STATE, 422. |
| API-REV-016 | GET | /api/v1/recommendations | List recommendations (paged, filtered, sorted, scoped). | rev.recommendations:V | Query: page, page_size, sort, filter, q → 200 Page[RecommendationListItem]; 401/403/422. |
| API-REV-017 | POST | /api/v1/recommendations | Create recommendations (draft for documents). | rev.recommendations:C | RecommendationCreate → 201 RecommendationRead; 409 DUPLICATE_*, 422. |
| API-REV-018 | GET | /api/v1/recommendations/{id} | Get one recommendations with lines and links. | rev.recommendations:V | → 200 RecommendationRead; 404. |
| API-REV-019 | PATCH | /api/v1/recommendations/{id} | Update recommendations (draft/editable fields only). | rev.recommendations:U | RecommendationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-020 | POST | /api/v1/recommendations/{id}/forward | Forward action on recommendations. | rev.recommendations:M | ForwardRequest (row_version, parameters) → 200 RecommendationRead; 409 INVALID_STATE, 422. |
| API-REV-021 | GET | /api/v1/decisions | List decisions (paged, filtered, sorted, scoped). | rev.decisions:V | Query: page, page_size, sort, filter, q → 200 Page[DecisionListItem]; 401/403/422. |
| API-REV-022 | POST | /api/v1/decisions | Create decisions (draft for documents). | rev.decisions:C | DecisionCreate → 201 DecisionRead; 409 DUPLICATE_*, 422. |
| API-REV-023 | GET | /api/v1/decisions/{id} | Get one decisions with lines and links. | rev.decisions:V | → 200 DecisionRead; 404. |
| API-REV-024 | POST | /api/v1/decisions/{id}/authorize | Authorize action on decisions. | rev.decisions:A | AuthorizeRequest (row_version, reason) → 200 DecisionRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-REV-01 | Case review › Assignments | /assignments | Allow only one active reviewer for a revision. | Filterable list with detail drawer. Show submissions, users, due on. | Search, inspect, claim | rev.assignments: API-REV-001–005 |
| UI-REV-02 | Case review › Findings | /findings | Block recommendation while any mandatory defect is open. | Filterable list with detail drawer. Show assignments, item code, severity, note. | Search, inspect, raise | rev.findings: API-REV-006–010 |
| UI-REV-03 | Case review › Corrections | /corrections | Require a response and a reviewer confirmation for each defect. | Filterable list with detail drawer. Show findings, response, resolved at. | Search, inspect, close | rev.corrections: API-REV-011–015 |
| UI-REV-04 | Case review › Recommendations | /recommendations | Bind the recommendation to the exact examined revision. | Filterable list with detail drawer. Show assignments, outcome, rationale. | Search, inspect, forward | rev.recommendations: API-REV-016–020 |
| UI-REV-05 | Case review › Decisions | /decisions | Require an independent approver and a reason for refusal. | Filterable list with detail drawer. Show recommendations, users, outcome, reason, decided at. | Search, inspect, authorize | rev.decisions: API-REV-021–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-051 | Claim assignments | FR-051; BR-REV-01 | Two simultaneous claims produce one winner. |
| AC-052 | Inspect assignments | FR-052 | Given two assignments records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-053 | Raise findings | FR-053; BR-REV-02 | One unresolved stall mismatch blocks clearance. |
| AC-054 | Inspect findings | FR-054 | Given two findings records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-055 | Close corrections | FR-055; BR-REV-03 | A blank response leaves the finding open. |
| AC-056 | Inspect corrections | FR-056 | Given two corrections records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-057 | Forward recommendations | FR-057 | A revision 1 recommendation cannot clear revision 2. |
| AC-058 | Inspect recommendations | FR-058 | Given two recommendations records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-059 | Authorize decisions | FR-059 | The submitting officer receives 403 on self-approval. |
| AC-060 | Inspect decisions | FR-060 | Given two decisions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-051 | Claim assignments | 3 | BR-REV-01 | assignments | API-REV-005 | UI-REV-01 | AC-051 | AT-051 ; TS-026 |
| FR-052 | Inspect assignments | 3 | — | assignments | API-REV-001, API-REV-003 | UI-REV-01 | AC-052 | AT-052 |
| FR-053 | Raise findings | 3 | BR-REV-02 | findings | API-REV-010 | UI-REV-02 | AC-053 | AT-053 ; TS-027 |
| FR-054 | Inspect findings | 3 | — | findings | API-REV-006, API-REV-008 | UI-REV-02 | AC-054 | AT-054 |
| FR-055 | Close corrections | 3 | BR-REV-03 | corrections | API-REV-015 | UI-REV-03 | AC-055 | AT-055 ; TS-028 |
| FR-056 | Inspect corrections | 3 | — | corrections | API-REV-011, API-REV-013 | UI-REV-03 | AC-056 | AT-056 |
| FR-057 | Forward recommendations | 3 | — | recommendations | API-REV-020 | UI-REV-04 | AC-057 | AT-057 ; TS-029 |
| FR-058 | Inspect recommendations | 3 | — | recommendations | API-REV-016, API-REV-018 | UI-REV-04 | AC-058 | AT-058 |
| FR-059 | Authorize decisions | 3 | — | decisions | API-REV-024 | UI-REV-05 | AC-059 | AT-059 ; TS-030 |
| FR-060 | Inspect decisions | 3 | — | decisions | API-REV-021, API-REV-023 | UI-REV-05 | AC-060 | AT-060 |

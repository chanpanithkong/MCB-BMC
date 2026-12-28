# M08 Annual renewal — build brief

- **Required Capabilities:** renewals, eligibility, year links, renewal diffs, successions
- **Depends on:** LIC
- **Phase:** 3
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-071 | M | Link renewals | The system shall resolve the prior number to a single verified predecessor. **Acceptance:** AC-071 (Section 22). **Trace:** Rules: BR-REN-01; Tables: renewals; API: API-REN-005; UI: UI-REN-01 |
| FR-072 | M | Inspect renewals | The system shall let the intake clerk locate renewals by record reference and inspect applications, letters, old letter no within the authorized scope. **Acceptance:** AC-072 (Section 22). **Trace:** Tables: renewals; API: API-REN-001, API-REN-003; UI: UI-REN-01 |
| FR-073 | M | Check eligibility | The system shall compare predecessor owner and store before renewal. **Acceptance:** AC-073 (Section 22). **Trace:** Rules: BR-REN-02; Tables: eligibility; API: API-REN-010; UI: UI-REN-02 |
| FR-074 | M | Inspect eligibility | The system shall let the intake clerk locate eligibility by record reference and inspect renewals, result, checked at within the authorized scope. **Acceptance:** AC-074 (Section 22). **Trace:** Tables: eligibility; API: API-REN-006, API-REN-008; UI: UI-REN-02 |
| FR-075 | M | Validate year links | The system shall require the target year to follow the predecessor year chronologically. **Acceptance:** AC-075 (Section 22). **Trace:** Rules: BR-REN-03; Tables: year_links; API: API-REN-015; UI: UI-REN-03 |
| FR-076 | M | Inspect year links | The system shall let the intake clerk locate year links by record reference and inspect renewals, operation years, previous year within the authorized scope. **Acceptance:** AC-076 (Section 22). **Trace:** Tables: year_links; API: API-REN-011, API-REN-013; UI: UI-REN-03 |
| FR-077 | M | Acknowledge renewal diffs | The system shall highlight every changed bilingual premises field before submission. **Acceptance:** AC-077 (Section 22). **Trace:** Tables: renewal_diffs; API: API-REN-020; UI: UI-REN-04 |
| FR-078 | M | Inspect renewal diffs | The system shall let the intake clerk locate renewal diffs by record reference and inspect renewals, field name, prior value, proposed value within the authorized scope. **Acceptance:** AC-078 (Section 22). **Trace:** Tables: renewal_diffs; API: API-REN-016, API-REN-018; UI: UI-REN-04 |
| FR-079 | M | Complete successions | The system shall preserve prior coverage until the successor is issued. **Acceptance:** AC-079 (Section 22). **Trace:** Tables: successions; API: API-REN-025; UI: UI-REN-05 |
| FR-080 | M | Inspect successions | The system shall let the intake clerk locate successions by record reference and inspect renewals, letters, effective on within the authorized scope. **Acceptance:** AC-080 (Section 22). **Trace:** Tables: successions; API: API-REN-021, API-REN-023; UI: UI-REN-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-REN-01 | Renewals | Resolve the prior number to a single verified predecessor. | Intake clerk records any exception. Two matching historical numbers force manual selection. |
| BR-REN-02 | Eligibility | Compare predecessor owner and store before renewal. | Intake clerk records any exception. A different owner sends the case to review. |
| BR-REN-03 | Year Links | Require the target year to follow the predecessor year chronologically. | Intake clerk records any exception. A 2026 to 2026 renewal fails. |

## Database tables

### `renewals`
_Renewals used to resolve the prior number to a single verified predecessor. Module: M08 Annual renewal. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": id UUID PK, tenant_id RLS, status, created_at/by, updated_at/by, row_version. |
| application_id | UUID | FK→applications | N | — | Application id for renewals. Enforce the same authority on both sides. |
| letter_id | UUID | FK→letters | N | — | Letter id for renewals. Enforce the same authority on both sides. |
| old_letter_no | TEXT | IDX | N | — | Old letter no for renewals. Preserve source formatting. |

### `eligibility`
_Eligibility used to compare predecessor owner and store before renewal. Module: M08 Annual renewal. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for eligibility. Enforce the same authority on both sides. |
| result | TEXT | — | N | — | Result for eligibility. Preserve source formatting. |
| checked_at | TIMESTAMPTZ | — | N | — | Checked at for eligibility. Validate before commit. |

### `year_links`
_Year links used to require the target year to follow the predecessor year chronologically. Module: M08 Annual renewal. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for year links. Enforce the same authority on both sides. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for year links. Enforce the same authority on both sides. |
| previous_year | TEXT | — | N | — | Previous year for year links. Preserve source formatting. |

### `renewal_diffs`
_Renewal diffs used to highlight every changed bilingual premises field before submission. Module: M08 Annual renewal. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for renewal diffs. Enforce the same authority on both sides. |
| field_name | TEXT | — | N | — | Field name for renewal diffs. Preserve source formatting. |
| prior_value | TEXT | — | N | — | Prior value for renewal diffs. Preserve source formatting. |
| proposed_value | TEXT | — | N | — | Proposed value for renewal diffs. Preserve source formatting. |

### `successions`
_Successions used to preserve prior coverage until the successor is issued. Module: M08 Annual renewal. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for successions. Enforce the same authority on both sides. |
| letter_id | UUID | FK→letters | N | — | Letter id for successions. Enforce the same authority on both sides. |
| effective_on | DATE | — | N | — | Effective on for successions. Validate before commit. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| renewals | M08 Annual renewal | draft → linked → checked → submitted → completed; submitted → refused |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-REN-001 | GET | /api/v1/renewals | List renewals (paged, filtered, sorted, scoped). | ren.renewals:V | Query: page, page_size, sort, filter, q → 200 Page[RenewalListItem]; 401/403/422. |
| API-REN-002 | POST | /api/v1/renewals | Create renewals (draft for documents). | ren.renewals:C | RenewalCreate → 201 RenewalRead; 409 DUPLICATE_*, 422. |
| API-REN-003 | GET | /api/v1/renewals/{id} | Get one renewals with lines and links. | ren.renewals:V | → 200 RenewalRead; 404. |
| API-REN-004 | PATCH | /api/v1/renewals/{id} | Update renewals (draft/editable fields only). | ren.renewals:U | RenewalUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-005 | POST | /api/v1/renewals/{id}/link | Link action on renewals. | ren.renewals:M | LinkRequest (row_version, parameters) → 200 RenewalRead; 409 INVALID_STATE, 422. |
| API-REN-006 | GET | /api/v1/eligibility | List eligibility (paged, filtered, sorted, scoped). | ren.eligibility:V | Query: page, page_size, sort, filter, q → 200 Page[EligibilityListItem]; 401/403/422. |
| API-REN-007 | POST | /api/v1/eligibility | Create eligibility (draft for documents). | ren.eligibility:C | EligibilityCreate → 201 EligibilityRead; 409 DUPLICATE_*, 422. |
| API-REN-008 | GET | /api/v1/eligibility/{id} | Get one eligibility with lines and links. | ren.eligibility:V | → 200 EligibilityRead; 404. |
| API-REN-009 | PATCH | /api/v1/eligibility/{id} | Update eligibility (draft/editable fields only). | ren.eligibility:U | EligibilityUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-010 | POST | /api/v1/eligibility/{id}/check | Check action on eligibility. | ren.eligibility:M | CheckRequest (row_version, parameters) → 200 EligibilityRead; 409 INVALID_STATE, 422. |
| API-REN-011 | GET | /api/v1/year-links | List year links (paged, filtered, sorted, scoped). | ren.year_links:V | Query: page, page_size, sort, filter, q → 200 Page[YearLinkListItem]; 401/403/422. |
| API-REN-012 | POST | /api/v1/year-links | Create year links (draft for documents). | ren.year_links:C | YearLinkCreate → 201 YearLinkRead; 409 DUPLICATE_*, 422. |
| API-REN-013 | GET | /api/v1/year-links/{id} | Get one year links with lines and links. | ren.year_links:V | → 200 YearLinkRead; 404. |
| API-REN-014 | PATCH | /api/v1/year-links/{id} | Update year links (draft/editable fields only). | ren.year_links:U | YearLinkUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-015 | POST | /api/v1/year-links/{id}/validate | Validate action on year links. | ren.year_links:M | ValidateRequest (row_version, parameters) → 200 YearLinkRead; 409 INVALID_STATE, 422. |
| API-REN-016 | GET | /api/v1/renewal-diffs | List renewal diffs (paged, filtered, sorted, scoped). | ren.renewal_diffs:V | Query: page, page_size, sort, filter, q → 200 Page[RenewalDiffListItem]; 401/403/422. |
| API-REN-017 | POST | /api/v1/renewal-diffs | Create renewal diffs (draft for documents). | ren.renewal_diffs:C | RenewalDiffCreate → 201 RenewalDiffRead; 409 DUPLICATE_*, 422. |
| API-REN-018 | GET | /api/v1/renewal-diffs/{id} | Get one renewal diffs with lines and links. | ren.renewal_diffs:V | → 200 RenewalDiffRead; 404. |
| API-REN-019 | PATCH | /api/v1/renewal-diffs/{id} | Update renewal diffs (draft/editable fields only). | ren.renewal_diffs:U | RenewalDiffUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-020 | POST | /api/v1/renewal-diffs/{id}/acknowledge | Acknowledge action on renewal diffs. | ren.renewal_diffs:M | AcknowledgeRequest (row_version, parameters) → 200 RenewalDiffRead; 409 INVALID_STATE, 422. |
| API-REN-021 | GET | /api/v1/successions | List successions (paged, filtered, sorted, scoped). | ren.successions:V | Query: page, page_size, sort, filter, q → 200 Page[SuccessionListItem]; 401/403/422. |
| API-REN-022 | POST | /api/v1/successions | Create successions (draft for documents). | ren.successions:C | SuccessionCreate → 201 SuccessionRead; 409 DUPLICATE_*, 422. |
| API-REN-023 | GET | /api/v1/successions/{id} | Get one successions with lines and links. | ren.successions:V | → 200 SuccessionRead; 404. |
| API-REN-024 | PATCH | /api/v1/successions/{id} | Update successions (draft/editable fields only). | ren.successions:U | SuccessionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-025 | POST | /api/v1/successions/{id}/complete | Complete action on successions. | ren.successions:M | CompleteRequest (row_version, parameters) → 200 SuccessionRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-REN-01 | Annual renewal › Renewals | /renewals | Resolve the prior number to a single verified predecessor. | Filterable list with detail drawer. Show applications, letters, old letter no. | Search, inspect, link | ren.renewals: API-REN-001–005 |
| UI-REN-02 | Annual renewal › Eligibility | /eligibility | Compare predecessor owner and store before renewal. | Filterable list with detail drawer. Show renewals, result, checked at. | Search, inspect, check | ren.eligibility: API-REN-006–010 |
| UI-REN-03 | Annual renewal › Year Links | /year-links | Require the target year to follow the predecessor year chronologically. | Filterable list with detail drawer. Show renewals, operation years, previous year. | Search, inspect, validate | ren.year_links: API-REN-011–015 |
| UI-REN-04 | Annual renewal › Renewal Diffs | /renewal-diffs | Highlight every changed bilingual premises field before submission. | Filterable list with detail drawer. Show renewals, field name, prior value, proposed value. | Search, inspect, acknowledge | ren.renewal_diffs: API-REN-016–020 |
| UI-REN-05 | Annual renewal › Successions | /successions | Preserve prior coverage until the successor is issued. | Filterable list with detail drawer. Show renewals, letters, effective on. | Search, inspect, complete | ren.successions: API-REN-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-071 | Link renewals | FR-071; BR-REN-01 | Two matching historical numbers force manual selection. |
| AC-072 | Inspect renewals | FR-072 | Given two renewals records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-073 | Check eligibility | FR-073; BR-REN-02 | A different owner sends the case to review. |
| AC-074 | Inspect eligibility | FR-074 | Given two eligibility records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-075 | Validate year links | FR-075; BR-REN-03 | A 2026 to 2026 renewal fails. |
| AC-076 | Inspect year links | FR-076 | Given two year links records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-077 | Acknowledge renewal diffs | FR-077 | Two changed descriptions show two differences. |
| AC-078 | Inspect renewal diffs | FR-078 | Given two renewal diffs records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-079 | Complete successions | FR-079 | A rejected 2027 request leaves 2026 history unchanged. |
| AC-080 | Inspect successions | FR-080 | Given two successions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-071 | Link renewals | 3 | BR-REN-01 | renewals | API-REN-005 | UI-REN-01 | AC-071 | AT-071 ; TS-036 |
| FR-072 | Inspect renewals | 3 | — | renewals | API-REN-001, API-REN-003 | UI-REN-01 | AC-072 | AT-072 |
| FR-073 | Check eligibility | 3 | BR-REN-02 | eligibility | API-REN-010 | UI-REN-02 | AC-073 | AT-073 ; TS-037 |
| FR-074 | Inspect eligibility | 3 | — | eligibility | API-REN-006, API-REN-008 | UI-REN-02 | AC-074 | AT-074 |
| FR-075 | Validate year links | 3 | BR-REN-03 | year_links | API-REN-015 | UI-REN-03 | AC-075 | AT-075 ; TS-038 |
| FR-076 | Inspect year links | 3 | — | year_links | API-REN-011, API-REN-013 | UI-REN-03 | AC-076 | AT-076 |
| FR-077 | Acknowledge renewal diffs | 3 | — | renewal_diffs | API-REN-020 | UI-REN-04 | AC-077 | AT-077 ; TS-039 |
| FR-078 | Inspect renewal diffs | 3 | — | renewal_diffs | API-REN-016, API-REN-018 | UI-REN-04 | AC-078 | AT-078 |
| FR-079 | Complete successions | 3 | — | successions | API-REN-025 | UI-REN-05 | AC-079 | AT-079 ; TS-040 |
| FR-080 | Inspect successions | 3 | — | successions | API-REN-021, API-REN-023 | UI-REN-05 | AC-080 | AT-080 |

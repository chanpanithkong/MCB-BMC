# M07 Licence letters — build brief

- **Required Capabilities:** number series, letters, letter snapshots, voids, replacements
- **Depends on:** REV
- **Phase:** 3
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-061 | M | Reserve number series | The system shall allocate numbers atomically within the approved series. **Acceptance:** AC-061 (Section 22). **Trace:** Rules: BR-LIC-01; Tables: number_series; API: API-LIC-005; UI: UI-LIC-01 |
| FR-062 | M | Inspect number series | The system shall let the approver locate number series by record reference and inspect operation years, prefix, last value within the authorized scope. **Acceptance:** AC-062 (Section 22). **Trace:** Tables: number_series; API: API-LIC-001, API-LIC-003; UI: UI-LIC-01 |
| FR-063 | M | Issue letters | The system shall issue once per approved decision and retain the original letter number on retry. **Acceptance:** AC-063 (Section 22). **Trace:** Rules: BR-LIC-02; Tables: letters; API: API-LIC-010; UI: UI-LIC-02 |
| FR-064 | M | Inspect letters | The system shall let the approver locate letters by record reference and inspect decisions, customers, stores, operation years, letter no, date en, date kh, source status, description en, description kh within the authorized scope. **Acceptance:** AC-064 (Section 22). **Trace:** Tables: letters; API: API-LIC-006, API-LIC-008; UI: UI-LIC-02 |
| FR-065 | M | Seal letter snapshots | The system shall freeze names, premises, dates and both descriptions together. **Acceptance:** AC-065 (Section 22). **Trace:** Rules: BR-LIC-03; Tables: letter_snapshots; API: API-LIC-014; UI: UI-LIC-03 |
| FR-066 | M | Inspect letter snapshots | The system shall let the approver locate letter snapshots by record reference and inspect letters, payload json, digest within the authorized scope. **Acceptance:** AC-066 (Section 22). **Trace:** Tables: letter_snapshots; API: API-LIC-011, API-LIC-013; UI: UI-LIC-03 |
| FR-067 | M | Confirm voids | The system shall retain a cancelled number with its explanation and prohibit reuse. **Acceptance:** AC-067 (Section 22). **Trace:** Tables: voids; API: API-LIC-019; UI: UI-LIC-04 |
| FR-068 | M | Inspect voids | The system shall let the approver locate voids by record reference and inspect letters, reason, authorized by within the authorized scope. **Acceptance:** AC-068 (Section 22). **Trace:** Tables: voids; API: API-LIC-015, API-LIC-017; UI: UI-LIC-04 |
| FR-069 | M | Link replacements | The system shall retain both letters when correcting a printed certificate. **Acceptance:** AC-069 (Section 22). **Trace:** Tables: replacements; API: API-LIC-024; UI: UI-LIC-05 |
| FR-070 | M | Inspect replacements | The system shall let the approver locate replacements by record reference and inspect letters, successor ref, reason within the authorized scope. **Acceptance:** AC-070 (Section 22). **Trace:** Tables: replacements; API: API-LIC-020, API-LIC-022; UI: UI-LIC-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-LIC-01 | Number Series | Allocate numbers atomically within the approved series. | Approver records any exception. With the counter at 114, two concurrent reservations yield 115 and 116. |
| BR-LIC-02 | Letters | Issue once per approved decision and retain the original letter number on retry. | Approver records any exception. Two identical requests create one letter. |
| BR-LIC-03 | Letter Snapshots | Freeze names, premises, dates and both descriptions together. | Approver records any exception. A later surname change leaves the sealed digest unchanged. |

## Database tables

### `number_series`
_Number series used to allocate numbers atomically within the approved series. Module: M07 Licence letters. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for number series. Enforce the same authority on both sides. |
| prefix | TEXT | — | N | — | Prefix for number series. Preserve source formatting. |
| last_value | INTEGER | — | N | — | Last value for number series. Validate before commit. |

### `letters`
_Letters used to issue once per approved decision and retain the original letter number on retry. Module: M07 Licence letters. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": id UUID PK, tenant_id RLS, status, created_at/by, updated_at/by, row_version. |
| issued_at | TIMESTAMPTZ | — | Y | — | Authoritative issue instant for new records. |
| series_id | UUID | FK→number_series | Y | — | Reference to number series allocated at issue. |
| civil_date | DATE | — | Y | — | Legal issue date in the authority calendar. |
| decision_id | UUID | FK→decisions | Y | — | Decision id for letters. Enforce the same authority on both sides. |
| customer_id | UUID | FK→customers | Y | — | Customer id for letters. Enforce the same authority on both sides. |
| store_id | UUID | FK→stores | Y | — | Store id for letters. Enforce the same authority on both sides. |
| operation_year_id | UUID | FK→operation_years | Y | — | Operation year id for letters. Enforce the same authority on both sides. |
| letter_no | TEXT | IDX | N | — | Letter no for letters. Preserve source formatting. |
| date_en | TEXT | — | Y | — | Date en for letters. Preserve source formatting. |
| date_kh | TEXT | — | Y | — | Date kh for letters. Preserve source formatting. |
| source_status | TEXT | — | Y | — | Source status for letters. Preserve source formatting. |
| description_en | TEXT | — | Y | — | Description en for letters. Preserve source formatting. |
| description_kh | TEXT | — | Y | — | Description kh for letters. Preserve source formatting. |

### `letter_snapshots`
_Letter snapshots used to freeze names, premises, dates and both descriptions together. Module: M07 Licence letters. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| case_policy_id | UUID | FK→case_policies | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| letter_id | UUID | FK→letters | N | — | Letter id for letter snapshots. Enforce the same authority on both sides. |
| payload_json | JSONB | — | N | — | Payload json for letter snapshots. Validate before commit. |
| digest | TEXT | — | N | — | Digest for letter snapshots. Preserve source formatting. |

### `voids`
_Voids used to retain a cancelled number with its explanation and prohibit reuse. Module: M07 Licence letters. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for voids. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for voids. Preserve source formatting. |
| authorized_by | TEXT | — | N | — | Authorized by for voids. Preserve source formatting. |

### `replacements`
_Replacements used to retain both letters when correcting a printed certificate. Module: M07 Licence letters. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for replacements. Enforce the same authority on both sides. |
| successor_ref | TEXT | — | N | — | Successor ref for replacements. Preserve source formatting. |
| reason | TEXT | — | N | — | Reason for replacements. Preserve source formatting. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| letters | M07 Licence letters | pending → issued → superseded; issued → voided; imported → verified |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LIC-001 | GET | /api/v1/number-series | List number series (paged, filtered, sorted, scoped). | lic.number_series:V | Query: page, page_size, sort, filter, q → 200 Page[NumberSerieListItem]; 401/403/422. |
| API-LIC-002 | POST | /api/v1/number-series | Create number series (draft for documents). | lic.number_series:C | NumberSerieCreate → 201 NumberSerieRead; 409 DUPLICATE_*, 422. |
| API-LIC-003 | GET | /api/v1/number-series/{id} | Get one number series with lines and links. | lic.number_series:V | → 200 NumberSerieRead; 404. |
| API-LIC-004 | PATCH | /api/v1/number-series/{id} | Update number series (draft/editable fields only). | lic.number_series:U | NumberSerieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-005 | POST | /api/v1/number-series/{id}/reserve | Reserve action on number series. | lic.number_series:M | ReserveRequest (row_version, parameters) → 200 NumberSerieRead; 409 INVALID_STATE, 422. |
| API-LIC-006 | GET | /api/v1/letters | List letters (paged, filtered, sorted, scoped). | lic.letters:V | Query: page, page_size, sort, filter, q → 200 Page[LetterListItem]; 401/403/422. |
| API-LIC-007 | POST | /api/v1/letters | Create letters (draft for documents). | lic.letters:C | LetterCreate → 201 LetterRead; 409 DUPLICATE_*, 422. |
| API-LIC-008 | GET | /api/v1/letters/{id} | Get one letters with lines and links. | lic.letters:V | → 200 LetterRead; 404. |
| API-LIC-009 | PATCH | /api/v1/letters/{id} | Update letters (draft/editable fields only). | lic.letters:U | LetterUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-010 | POST | /api/v1/letters/{id}/issue | Issue action on letters. | lic.letters:M | IssueRequest (row_version, parameters) → 200 LetterRead; 409 INVALID_STATE, 422. |
| API-LIC-011 | GET | /api/v1/letter-snapshots | List letter snapshots (paged, filtered, sorted, scoped). | lic.letter_snapshots:V | Query: page, page_size, sort, filter, q → 200 Page[LetterSnapshotListItem]; 401/403/422. |
| API-LIC-012 | POST | /api/v1/letter-snapshots | Create letter snapshots (draft for documents). | lic.letter_snapshots:C | LetterSnapshotCreate → 201 LetterSnapshotRead; 409 DUPLICATE_*, 422. |
| API-LIC-013 | GET | /api/v1/letter-snapshots/{id} | Get one letter snapshots with lines and links. | lic.letter_snapshots:V | → 200 LetterSnapshotRead; 404. |
| API-LIC-014 | POST | /api/v1/letter-snapshots/{id}/seal | Seal action on letter snapshots. | lic.letter_snapshots:M | SealRequest (row_version, parameters) → 200 LetterSnapshotRead; 409 INVALID_STATE, 422. |
| API-LIC-015 | GET | /api/v1/voids | List voids (paged, filtered, sorted, scoped). | lic.voids:V | Query: page, page_size, sort, filter, q → 200 Page[VoidListItem]; 401/403/422. |
| API-LIC-016 | POST | /api/v1/voids | Create voids (draft for documents). | lic.voids:C | VoidCreate → 201 VoidRead; 409 DUPLICATE_*, 422. |
| API-LIC-017 | GET | /api/v1/voids/{id} | Get one voids with lines and links. | lic.voids:V | → 200 VoidRead; 404. |
| API-LIC-018 | PATCH | /api/v1/voids/{id} | Update voids (draft/editable fields only). | lic.voids:U | VoidUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-019 | POST | /api/v1/voids/{id}/confirm | Confirm action on voids. | lic.voids:M | ConfirmRequest (row_version, parameters) → 200 VoidRead; 409 INVALID_STATE, 422. |
| API-LIC-020 | GET | /api/v1/replacements | List replacements (paged, filtered, sorted, scoped). | lic.replacements:V | Query: page, page_size, sort, filter, q → 200 Page[ReplacementListItem]; 401/403/422. |
| API-LIC-021 | POST | /api/v1/replacements | Create replacements (draft for documents). | lic.replacements:C | ReplacementCreate → 201 ReplacementRead; 409 DUPLICATE_*, 422. |
| API-LIC-022 | GET | /api/v1/replacements/{id} | Get one replacements with lines and links. | lic.replacements:V | → 200 ReplacementRead; 404. |
| API-LIC-023 | PATCH | /api/v1/replacements/{id} | Update replacements (draft/editable fields only). | lic.replacements:U | ReplacementUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-024 | POST | /api/v1/replacements/{id}/link | Link action on replacements. | lic.replacements:M | LinkRequest (row_version, parameters) → 200 ReplacementRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LIC-01 | Licence letters › Number Series | /number-series | Allocate numbers atomically within the approved series. | Filterable list with detail drawer. Show operation years, prefix, last value. | Search, inspect, reserve | lic.number_series: API-LIC-001–005 |
| UI-LIC-02 | Licence letters › Letters | /letters | Issue once per approved decision and retain the original letter number on retry. | Filterable list with detail drawer. Show decisions, customers, stores, operation years, letter no, date en, date kh, source status, description en, description kh. | Search, inspect, issue | lic.letters: API-LIC-006–010 |
| UI-LIC-03 | Licence letters › Letter Snapshots | /letter-snapshots | Freeze names, premises, dates and both descriptions together. | Filterable list with detail drawer. Show letters, payload json, digest. | Search, inspect, seal | lic.letter_snapshots: API-LIC-011–014 |
| UI-LIC-04 | Licence letters › Voids | /voids | Retain a cancelled number with its explanation and prohibit reuse. | Filterable list with detail drawer. Show letters, reason, authorized by. | Search, inspect, confirm | lic.voids: API-LIC-015–019 |
| UI-LIC-05 | Licence letters › Replacements | /replacements | Retain both letters when correcting a printed certificate. | Filterable list with detail drawer. Show letters, successor ref, reason. | Search, inspect, link | lic.replacements: API-LIC-020–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-061 | Reserve number series | FR-061; BR-LIC-01 | With the counter at 114, two concurrent reservations yield 115 and 116. |
| AC-062 | Inspect number series | FR-062 | Given two number series records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-063 | Issue letters | FR-063; BR-LIC-02 | Two identical requests create one letter. |
| AC-064 | Inspect letters | FR-064 | Given two letters records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-065 | Seal letter snapshots | FR-065; BR-LIC-03 | A later surname change leaves the sealed digest unchanged. |
| AC-066 | Inspect letter snapshots | FR-066 | Given two letter snapshots records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-067 | Confirm voids | FR-067 | Voiding 115 leaves 116 as the next slot if 115 was last. |
| AC-068 | Inspect voids | FR-068 | Given two voids records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-069 | Link replacements | FR-069 | A replacement points back to one superseded original. |
| AC-070 | Inspect replacements | FR-070 | Given two replacements records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-061 | Reserve number series | 3 | BR-LIC-01 | number_series | API-LIC-005 | UI-LIC-01 | AC-061 | AT-061 ; TS-031 |
| FR-062 | Inspect number series | 3 | — | number_series | API-LIC-001, API-LIC-003 | UI-LIC-01 | AC-062 | AT-062 |
| FR-063 | Issue letters | 3 | BR-LIC-02 | letters | API-LIC-010 | UI-LIC-02 | AC-063 | AT-063 ; TS-032 |
| FR-064 | Inspect letters | 3 | — | letters | API-LIC-006, API-LIC-008 | UI-LIC-02 | AC-064 | AT-064 |
| FR-065 | Seal letter snapshots | 3 | BR-LIC-03 | letter_snapshots | API-LIC-014 | UI-LIC-03 | AC-065 | AT-065 ; TS-033 |
| FR-066 | Inspect letter snapshots | 3 | — | letter_snapshots | API-LIC-011, API-LIC-013 | UI-LIC-03 | AC-066 | AT-066 |
| FR-067 | Confirm voids | 3 | — | voids | API-LIC-019 | UI-LIC-04 | AC-067 | AT-067 ; TS-034 |
| FR-068 | Inspect voids | 3 | — | voids | API-LIC-015, API-LIC-017 | UI-LIC-04 | AC-068 | AT-068 |
| FR-069 | Link replacements | 3 | — | replacements | API-LIC-024 | UI-LIC-05 | AC-069 | AT-069 ; TS-035 |
| FR-070 | Inspect replacements | 3 | — | replacements | API-LIC-020, API-LIC-022 | UI-LIC-05 | AC-070 | AT-070 |

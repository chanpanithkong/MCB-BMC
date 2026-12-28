# M03 Applicant register — build brief

- **Required Capabilities:** customers, identities, addresses, aliases, duplicate cases
- **Depends on:** GEO
- **Phase:** 2
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-021 | M | Check customers | The system shall flag a future birth date without imposing an age threshold. **Acceptance:** AC-021 (Section 22). **Trace:** Rules: BR-CUS-01; Tables: customers; API: API-CUS-005; UI: UI-CUS-01 |
| FR-022 | M | Inspect customers | The system shall let the intake clerk locate customers by record reference and inspect tenants, family kh, given kh, family en, given en, dob, gender, nationality, phone within the authorized scope. **Acceptance:** AC-022 (Section 22). **Trace:** Tables: customers; API: API-CUS-001, API-CUS-003; UI: UI-CUS-01 |
| FR-023 | M | Match identities | The system shall compare normalized identity keys within the authority without exposing full numbers. **Acceptance:** AC-023 (Section 22). **Trace:** Rules: BR-CUS-02; Tables: identities; API: API-CUS-010; UI: UI-CUS-02 |
| FR-024 | M | Inspect identities | The system shall let the intake clerk locate identities by record reference and inspect customers, nid ciphertext, nid match key within the authorized scope. **Acceptance:** AC-024 (Section 22). **Trace:** Tables: identities; API: API-CUS-006, API-CUS-008; UI: UI-CUS-02 |
| FR-025 | M | Confirm addresses | The system shall maintain birth and current residence as independent paths. **Acceptance:** AC-025 (Section 22). **Trace:** Rules: BR-CUS-03; Tables: addresses; API: API-CUS-015; UI: UI-CUS-03 |
| FR-026 | M | Inspect addresses | The system shall let the intake clerk locate addresses by record reference and inspect customers, villages, address kind, house no, street no, group no within the authorized scope. **Acceptance:** AC-026 (Section 22). **Trace:** Tables: addresses; API: API-CUS-011, API-CUS-013; UI: UI-CUS-03 |
| FR-027 | M | Index aliases | The system shall find alternate English spellings without replacing Khmer legal names. **Acceptance:** AC-027 (Section 22). **Trace:** Tables: aliases; API: API-CUS-020; UI: UI-CUS-04 |
| FR-028 | M | Inspect aliases | The system shall let the intake clerk locate aliases by record reference and inspect customers, spelling, locale within the authorized scope. **Acceptance:** AC-028 (Section 22). **Trace:** Tables: aliases; API: API-CUS-016, API-CUS-018; UI: UI-CUS-04 |
| FR-029 | M | Resolve duplicate cases | The system shall require a recorded decision before linking suspected duplicates. **Acceptance:** AC-029 (Section 22). **Trace:** Tables: duplicate_cases; API: API-CUS-025; UI: UI-CUS-05 |
| FR-030 | M | Inspect duplicate cases | The system shall let the intake clerk locate duplicate cases by record reference and inspect customers, other ref, reason within the authorized scope. **Acceptance:** AC-030 (Section 22). **Trace:** Tables: duplicate_cases; API: API-CUS-021, API-CUS-023; UI: UI-CUS-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-CUS-01 | Customers | Flag a future birth date without imposing an age threshold. | Intake clerk records any exception. Tomorrow fails with a field error. |
| BR-CUS-02 | Identities | Compare normalized identity keys within the authority without exposing full numbers. | Intake clerk records any exception. Two identical keys yield one masked candidate. |
| BR-CUS-03 | Addresses | Maintain birth and current residence as independent paths. | Intake clerk records any exception. Changing current village leaves all four birth levels intact. |

## Database tables

### `customers`
_Customers used to flag a future birth date without imposing an age threshold. Module: M03 Applicant register. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for customers. Enforce the same authority on both sides. |
| family_kh | TEXT | — | Y | — | Family kh for customers. Preserve source formatting. |
| given_kh | TEXT | — | Y | — | Given kh for customers. Preserve source formatting. |
| family_en | TEXT | — | Y | — | Family en for customers. Preserve source formatting. |
| given_en | TEXT | — | Y | — | Given en for customers. Preserve source formatting. |
| dob | DATE | — | Y | — | Dob for customers. Validate before commit. |
| gender | TEXT | — | Y | — | Gender for customers. Preserve source formatting. |
| nationality | TEXT | — | Y | — | Nationality for customers. Preserve source formatting. |
| phone | TEXT | — | Y | — | Phone for customers. Preserve source formatting. |

### `identities`
_Identities used to compare normalized identity keys within the authority without exposing full numbers. Module: M03 Applicant register. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for identities. Enforce the same authority on both sides. |
| nid_ciphertext | TEXT | — | N | — | Nid ciphertext for identities. Preserve source formatting. |
| nid_match_key | TEXT | — | N | — | Nid match key for identities. Preserve source formatting. |

### `addresses`
_Addresses used to maintain birth and current residence as independent paths. Module: M03 Applicant register. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| customer_id | UUID | FK→customers | N | — | Customer id for addresses. Enforce the same authority on both sides. |
| village_id | UUID | FK→villages | Y | — | Village id for addresses. Enforce the same authority on both sides. |
| address_kind | TEXT | — | N | — | Address kind for addresses. Preserve source formatting. |
| house_no | TEXT | IDX | Y | — | House no for addresses. Preserve source formatting. |
| street_no | TEXT | IDX | Y | — | Street no for addresses. Preserve source formatting. |
| group_no | TEXT | IDX | Y | — | Group no for addresses. Preserve source formatting. |

### `aliases`
_Aliases used to find alternate English spellings without replacing Khmer legal names. Module: M03 Applicant register. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for aliases. Enforce the same authority on both sides. |
| spelling | TEXT | — | N | — | Spelling for aliases. Preserve source formatting. |
| locale | TEXT | — | N | — | Locale for aliases. Preserve source formatting. |

### `duplicate_cases`
_Duplicate cases used to require a recorded decision before linking suspected duplicates. Module: M03 Applicant register. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for duplicate cases. Enforce the same authority on both sides. |
| other_ref | TEXT | — | N | — | Other ref for duplicate cases. Preserve source formatting. |
| reason | TEXT | — | N | — | Reason for duplicate cases. Preserve source formatting. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-CUS-001 | GET | /api/v1/customers | List customers (paged, filtered, sorted, scoped). | cus.customers:V | Query: page, page_size, sort, filter, q → 200 Page[CustomerListItem]; 401/403/422. |
| API-CUS-002 | POST | /api/v1/customers | Create customers (draft for documents). | cus.customers:C | CustomerCreate → 201 CustomerRead; 409 DUPLICATE_*, 422. |
| API-CUS-003 | GET | /api/v1/customers/{id} | Get one customers with lines and links. | cus.customers:V | → 200 CustomerRead; 404. |
| API-CUS-004 | PATCH | /api/v1/customers/{id} | Update customers (draft/editable fields only). | cus.customers:U | CustomerUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-005 | POST | /api/v1/customers/{id}/check | Check action on customers. | cus.customers:M | CheckRequest (row_version, parameters) → 200 CustomerRead; 409 INVALID_STATE, 422. |
| API-CUS-006 | GET | /api/v1/identities | List identities (paged, filtered, sorted, scoped). | cus.identities:V | Query: page, page_size, sort, filter, q → 200 Page[IdentitieListItem]; 401/403/422. |
| API-CUS-007 | POST | /api/v1/identities | Create identities (draft for documents). | cus.identities:C | IdentitieCreate → 201 IdentitieRead; 409 DUPLICATE_*, 422. |
| API-CUS-008 | GET | /api/v1/identities/{id} | Get one identities with lines and links. | cus.identities:V | → 200 IdentitieRead; 404. |
| API-CUS-009 | PATCH | /api/v1/identities/{id} | Update identities (draft/editable fields only). | cus.identities:U | IdentitieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-010 | POST | /api/v1/identities/{id}/match | Match action on identities. | cus.identities:M | MatchRequest (row_version, parameters) → 200 IdentitieRead; 409 INVALID_STATE, 422. |
| API-CUS-011 | GET | /api/v1/addresses | List addresses (paged, filtered, sorted, scoped). | cus.addresses:V | Query: page, page_size, sort, filter, q → 200 Page[AddresseListItem]; 401/403/422. |
| API-CUS-012 | POST | /api/v1/addresses | Create addresses (draft for documents). | cus.addresses:C | AddresseCreate → 201 AddresseRead; 409 DUPLICATE_*, 422. |
| API-CUS-013 | GET | /api/v1/addresses/{id} | Get one addresses with lines and links. | cus.addresses:V | → 200 AddresseRead; 404. |
| API-CUS-014 | PATCH | /api/v1/addresses/{id} | Update addresses (draft/editable fields only). | cus.addresses:U | AddresseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-015 | POST | /api/v1/addresses/{id}/confirm | Confirm action on addresses. | cus.addresses:M | ConfirmRequest (row_version, parameters) → 200 AddresseRead; 409 INVALID_STATE, 422. |
| API-CUS-016 | GET | /api/v1/aliases | List aliases (paged, filtered, sorted, scoped). | cus.aliases:V | Query: page, page_size, sort, filter, q → 200 Page[AliaseListItem]; 401/403/422. |
| API-CUS-017 | POST | /api/v1/aliases | Create aliases (draft for documents). | cus.aliases:C | AliaseCreate → 201 AliaseRead; 409 DUPLICATE_*, 422. |
| API-CUS-018 | GET | /api/v1/aliases/{id} | Get one aliases with lines and links. | cus.aliases:V | → 200 AliaseRead; 404. |
| API-CUS-019 | PATCH | /api/v1/aliases/{id} | Update aliases (draft/editable fields only). | cus.aliases:U | AliaseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-020 | POST | /api/v1/aliases/{id}/index | Index action on aliases. | cus.aliases:M | IndexRequest (row_version, parameters) → 200 AliaseRead; 409 INVALID_STATE, 422. |
| API-CUS-021 | GET | /api/v1/duplicate-cases | List duplicate cases (paged, filtered, sorted, scoped). | cus.duplicate_cases:V | Query: page, page_size, sort, filter, q → 200 Page[DuplicateCaseListItem]; 401/403/422. |
| API-CUS-022 | POST | /api/v1/duplicate-cases | Create duplicate cases (draft for documents). | cus.duplicate_cases:C | DuplicateCaseCreate → 201 DuplicateCaseRead; 409 DUPLICATE_*, 422. |
| API-CUS-023 | GET | /api/v1/duplicate-cases/{id} | Get one duplicate cases with lines and links. | cus.duplicate_cases:V | → 200 DuplicateCaseRead; 404. |
| API-CUS-024 | PATCH | /api/v1/duplicate-cases/{id} | Update duplicate cases (draft/editable fields only). | cus.duplicate_cases:U | DuplicateCaseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-025 | POST | /api/v1/duplicate-cases/{id}/resolve | Resolve action on duplicate cases. | cus.duplicate_cases:M | ResolveRequest (row_version, parameters) → 200 DuplicateCaseRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-CUS-01 | Applicant register › Customers | /customers | Flag a future birth date without imposing an age threshold. | Filterable list with detail drawer. Show tenants, family kh, given kh, family en, given en, dob, gender, nationality, phone. | Search, inspect, check | cus.customers: API-CUS-001–005 |
| UI-CUS-02 | Applicant register › Identities | /identities | Compare normalized identity keys within the authority without exposing full numbers. | Filterable list with detail drawer. Show customers, nid ciphertext, nid match key. | Search, inspect, match | cus.identities: API-CUS-006–010 |
| UI-CUS-03 | Applicant register › Addresses | /addresses | Maintain birth and current residence as independent paths. | Filterable list with detail drawer. Show customers, villages, address kind, house no, street no, group no. | Search, inspect, confirm | cus.addresses: API-CUS-011–015 |
| UI-CUS-04 | Applicant register › Aliases | /aliases | Find alternate english spellings without replacing khmer legal names. | Filterable list with detail drawer. Show customers, spelling, locale. | Search, inspect, index | cus.aliases: API-CUS-016–020 |
| UI-CUS-05 | Applicant register › Duplicate Cases | /duplicate-cases | Require a recorded decision before linking suspected duplicates. | Filterable list with detail drawer. Show customers, other ref, reason. | Search, inspect, resolve | cus.duplicate_cases: API-CUS-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-021 | Check customers | FR-021; BR-CUS-01 | Tomorrow fails with a field error. |
| AC-022 | Inspect customers | FR-022 | Given two customers records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-023 | Match identities | FR-023; BR-CUS-02 | Two identical keys yield one masked candidate. |
| AC-024 | Inspect identities | FR-024 | Given two identities records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-025 | Confirm addresses | FR-025; BR-CUS-03 | Changing current village leaves all four birth levels intact. |
| AC-026 | Inspect addresses | FR-026 | Given two addresses records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-027 | Index aliases | FR-027 | Searching SOK returns the linked person once. |
| AC-028 | Inspect aliases | FR-028 | Given two aliases records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-029 | Resolve duplicate cases | FR-029 | Two applicants sharing a phone remain distinct until review. |
| AC-030 | Inspect duplicate cases | FR-030 | Given two duplicate cases records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-021 | Check customers | 2 | BR-CUS-01 | customers | API-CUS-005 | UI-CUS-01 | AC-021 | AT-021 ; TS-011 |
| FR-022 | Inspect customers | 2 | — | customers | API-CUS-001, API-CUS-003 | UI-CUS-01 | AC-022 | AT-022 |
| FR-023 | Match identities | 2 | BR-CUS-02 | identities | API-CUS-010 | UI-CUS-02 | AC-023 | AT-023 ; TS-012 |
| FR-024 | Inspect identities | 2 | — | identities | API-CUS-006, API-CUS-008 | UI-CUS-02 | AC-024 | AT-024 |
| FR-025 | Confirm addresses | 2 | BR-CUS-03 | addresses | API-CUS-015 | UI-CUS-03 | AC-025 | AT-025 ; TS-013 |
| FR-026 | Inspect addresses | 2 | — | addresses | API-CUS-011, API-CUS-013 | UI-CUS-03 | AC-026 | AT-026 |
| FR-027 | Index aliases | 2 | — | aliases | API-CUS-020 | UI-CUS-04 | AC-027 | AT-027 ; TS-014 |
| FR-028 | Inspect aliases | 2 | — | aliases | API-CUS-016, API-CUS-018 | UI-CUS-04 | AC-028 | AT-028 |
| FR-029 | Resolve duplicate cases | 2 | — | duplicate_cases | API-CUS-025 | UI-CUS-05 | AC-029 | AT-029 ; TS-015 |
| FR-030 | Inspect duplicate cases | 2 | — | duplicate_cases | API-CUS-021, API-CUS-023 | UI-CUS-05 | AC-030 | AT-030 |

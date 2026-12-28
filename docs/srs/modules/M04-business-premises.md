# M04 Business premises — build brief

- **Required Capabilities:** companies, stores, site addresses, site changes, site checks
- **Depends on:** CUS
- **Phase:** 2
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-031 | M | Verify companies | The system shall preserve the exact business name used on the application. **Acceptance:** AC-031 (Section 22). **Trace:** Rules: BR-SIT-01; Tables: companies; API: API-SIT-005; UI: UI-SIT-01 |
| FR-032 | M | Inspect companies | The system shall let the intake clerk locate companies by record reference and inspect customers, trading name within the authorized scope. **Acceptance:** AC-032 (Section 22). **Trace:** Tables: companies; API: API-SIT-001, API-SIT-003; UI: UI-SIT-01 |
| FR-033 | M | Check stores | The system shall retain separate Khmer and English stall numbers. **Acceptance:** AC-033 (Section 22). **Trace:** Rules: BR-SIT-02; Tables: stores; API: API-SIT-010; UI: UI-SIT-02 |
| FR-034 | M | Inspect stores | The system shall let the intake clerk locate stores by record reference and inspect companies, villages, store no en, store no kh within the authorized scope. **Acceptance:** AC-034 (Section 22). **Trace:** Tables: stores; API: API-SIT-006, API-SIT-008; UI: UI-SIT-02 |
| FR-035 | M | Confirm site addresses | The system shall block certification when either required address rendering is absent. **Acceptance:** AC-035 (Section 22). **Trace:** Rules: BR-SIT-03; Tables: site_addresses; API: API-SIT-015; UI: UI-SIT-03 |
| FR-036 | M | Inspect site addresses | The system shall let the intake clerk locate site addresses by record reference and inspect stores, line en, line kh within the authorized scope. **Acceptance:** AC-036 (Section 22). **Trace:** Tables: site_addresses; API: API-SIT-011, API-SIT-013; UI: UI-SIT-03 |
| FR-037 | M | Apply site changes | The system shall version relocation independently from the owner’s residence. **Acceptance:** AC-037 (Section 22). **Trace:** Tables: site_changes; API: API-SIT-020; UI: UI-SIT-04 |
| FR-038 | M | Inspect site changes | The system shall let the intake clerk locate site changes by record reference and inspect stores, effective on, reason within the authorized scope. **Acceptance:** AC-038 (Section 22). **Trace:** Tables: site_changes; API: API-SIT-016, API-SIT-018; UI: UI-SIT-04 |
| FR-039 | M | Complete site checks | The system shall record premises findings against the inspected location version. **Acceptance:** AC-039 (Section 22). **Trace:** Tables: site_checks; API: API-SIT-025; UI: UI-SIT-05 |
| FR-040 | M | Inspect site checks | The system shall let the intake clerk locate site checks by record reference and inspect stores, outcome, checked on within the authorized scope. **Acceptance:** AC-040 (Section 22). **Trace:** Tables: site_checks; API: API-SIT-021, API-SIT-023; UI: UI-SIT-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-SIT-01 | Companies | Preserve the exact business name used on the application. | Intake clerk records any exception. Two spaces inside a submitted trading name survive preview. |
| BR-SIT-02 | Stores | Retain separate khmer and english stall numbers. | Intake clerk records any exception. 007 and ០០៧ appear in their respective layouts. |
| BR-SIT-03 | Site Addresses | Block certification when either required address rendering is absent. | Intake clerk records any exception. A missing Khmer line produces one correction. |

## Database tables

### `companies`
_Companies used to preserve the exact business name used on the application. Module: M04 Business premises. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for companies. Enforce the same authority on both sides. |
| trading_name | TEXT | — | N | — | Trading name for companies. Preserve source formatting. |

### `stores`
_Stores used to retain separate Khmer and English stall numbers. Module: M04 Business premises. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| local_numbers | JSONB | — | Y | — | Language-tagged premises identifiers. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| company_id | UUID | FK→companies | N | — | Company id for stores. Enforce the same authority on both sides. |
| village_id | UUID | FK→villages | Y | — | Village id for stores. Enforce the same authority on both sides. |
| store_no_en | TEXT | — | Y | — | Store no en for stores. Preserve source formatting. |
| store_no_kh | TEXT | — | Y | — | Store no kh for stores. Preserve source formatting. |

### `site_addresses`
_Site addresses used to block certification when either required address rendering is absent. Module: M04 Business premises. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| localized_lines | JSONB | — | Y | — | Verified address strings by official language. |
| store_id | UUID | FK→stores | N | — | Store id for site addresses. Enforce the same authority on both sides. |
| line_en | TEXT | — | Y | — | Line en for site addresses. Preserve source formatting. |
| line_kh | TEXT | — | Y | — | Line kh for site addresses. Preserve source formatting. |

### `site_changes`
_Site changes used to version relocation independently from the owner’s residence. Module: M04 Business premises. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| store_id | UUID | FK→stores | N | — | Store id for site changes. Enforce the same authority on both sides. |
| effective_on | DATE | — | N | — | Effective on for site changes. Validate before commit. |
| reason | TEXT | — | N | — | Reason for site changes. Preserve source formatting. |

### `site_checks`
_Site checks used to record premises findings against the inspected location version. Module: M04 Business premises. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| store_id | UUID | FK→stores | N | — | Store id for site checks. Enforce the same authority on both sides. |
| outcome | TEXT | — | N | — | Outcome for site checks. Preserve source formatting. |
| checked_on | DATE | — | N | — | Checked on for site checks. Validate before commit. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-SIT-001 | GET | /api/v1/companies | List companies (paged, filtered, sorted, scoped). | sit.companies:V | Query: page, page_size, sort, filter, q → 200 Page[CompanieListItem]; 401/403/422. |
| API-SIT-002 | POST | /api/v1/companies | Create companies (draft for documents). | sit.companies:C | CompanieCreate → 201 CompanieRead; 409 DUPLICATE_*, 422. |
| API-SIT-003 | GET | /api/v1/companies/{id} | Get one companies with lines and links. | sit.companies:V | → 200 CompanieRead; 404. |
| API-SIT-004 | PATCH | /api/v1/companies/{id} | Update companies (draft/editable fields only). | sit.companies:U | CompanieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-005 | POST | /api/v1/companies/{id}/verify | Verify action on companies. | sit.companies:M | VerifyRequest (row_version, parameters) → 200 CompanieRead; 409 INVALID_STATE, 422. |
| API-SIT-006 | GET | /api/v1/stores | List stores (paged, filtered, sorted, scoped). | sit.stores:V | Query: page, page_size, sort, filter, q → 200 Page[StoreListItem]; 401/403/422. |
| API-SIT-007 | POST | /api/v1/stores | Create stores (draft for documents). | sit.stores:C | StoreCreate → 201 StoreRead; 409 DUPLICATE_*, 422. |
| API-SIT-008 | GET | /api/v1/stores/{id} | Get one stores with lines and links. | sit.stores:V | → 200 StoreRead; 404. |
| API-SIT-009 | PATCH | /api/v1/stores/{id} | Update stores (draft/editable fields only). | sit.stores:U | StoreUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-010 | POST | /api/v1/stores/{id}/check | Check action on stores. | sit.stores:M | CheckRequest (row_version, parameters) → 200 StoreRead; 409 INVALID_STATE, 422. |
| API-SIT-011 | GET | /api/v1/site-addresses | List site addresses (paged, filtered, sorted, scoped). | sit.site_addresses:V | Query: page, page_size, sort, filter, q → 200 Page[SiteAddresseListItem]; 401/403/422. |
| API-SIT-012 | POST | /api/v1/site-addresses | Create site addresses (draft for documents). | sit.site_addresses:C | SiteAddresseCreate → 201 SiteAddresseRead; 409 DUPLICATE_*, 422. |
| API-SIT-013 | GET | /api/v1/site-addresses/{id} | Get one site addresses with lines and links. | sit.site_addresses:V | → 200 SiteAddresseRead; 404. |
| API-SIT-014 | PATCH | /api/v1/site-addresses/{id} | Update site addresses (draft/editable fields only). | sit.site_addresses:U | SiteAddresseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-015 | POST | /api/v1/site-addresses/{id}/confirm | Confirm action on site addresses. | sit.site_addresses:M | ConfirmRequest (row_version, parameters) → 200 SiteAddresseRead; 409 INVALID_STATE, 422. |
| API-SIT-016 | GET | /api/v1/site-changes | List site changes (paged, filtered, sorted, scoped). | sit.site_changes:V | Query: page, page_size, sort, filter, q → 200 Page[SiteChangeListItem]; 401/403/422. |
| API-SIT-017 | POST | /api/v1/site-changes | Create site changes (draft for documents). | sit.site_changes:C | SiteChangeCreate → 201 SiteChangeRead; 409 DUPLICATE_*, 422. |
| API-SIT-018 | GET | /api/v1/site-changes/{id} | Get one site changes with lines and links. | sit.site_changes:V | → 200 SiteChangeRead; 404. |
| API-SIT-019 | PATCH | /api/v1/site-changes/{id} | Update site changes (draft/editable fields only). | sit.site_changes:U | SiteChangeUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-020 | POST | /api/v1/site-changes/{id}/apply | Apply action on site changes. | sit.site_changes:M | ApplyRequest (row_version, parameters) → 200 SiteChangeRead; 409 INVALID_STATE, 422. |
| API-SIT-021 | GET | /api/v1/site-checks | List site checks (paged, filtered, sorted, scoped). | sit.site_checks:V | Query: page, page_size, sort, filter, q → 200 Page[SiteCheckListItem]; 401/403/422. |
| API-SIT-022 | POST | /api/v1/site-checks | Create site checks (draft for documents). | sit.site_checks:C | SiteCheckCreate → 201 SiteCheckRead; 409 DUPLICATE_*, 422. |
| API-SIT-023 | GET | /api/v1/site-checks/{id} | Get one site checks with lines and links. | sit.site_checks:V | → 200 SiteCheckRead; 404. |
| API-SIT-024 | PATCH | /api/v1/site-checks/{id} | Update site checks (draft/editable fields only). | sit.site_checks:U | SiteCheckUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-025 | POST | /api/v1/site-checks/{id}/complete | Complete action on site checks. | sit.site_checks:M | CompleteRequest (row_version, parameters) → 200 SiteCheckRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-SIT-01 | Business premises › Companies | /companies | Preserve the exact business name used on the application. | Filterable list with detail drawer. Show customers, trading name. | Search, inspect, verify | sit.companies: API-SIT-001–005 |
| UI-SIT-02 | Business premises › Stores | /stores | Retain separate khmer and english stall numbers. | Filterable list with detail drawer. Show companies, villages, store no en, store no kh. | Search, inspect, check | sit.stores: API-SIT-006–010 |
| UI-SIT-03 | Business premises › Site Addresses | /site-addresses | Block certification when either required address rendering is absent. | Filterable list with detail drawer. Show stores, line en, line kh. | Search, inspect, confirm | sit.site_addresses: API-SIT-011–015 |
| UI-SIT-04 | Business premises › Site Changes | /site-changes | Version relocation independently from the owner’s residence. | Filterable list with detail drawer. Show stores, effective on, reason. | Search, inspect, apply | sit.site_changes: API-SIT-016–020 |
| UI-SIT-05 | Business premises › Site Checks | /site-checks | Record premises findings against the inspected location version. | Filterable list with detail drawer. Show stores, outcome, checked on. | Search, inspect, complete | sit.site_checks: API-SIT-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-031 | Verify companies | FR-031; BR-SIT-01 | Two spaces inside a submitted trading name survive preview. |
| AC-032 | Inspect companies | FR-032 | Given two companies records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-033 | Check stores | FR-033; BR-SIT-02 | 007 and ០០៧ appear in their respective layouts. |
| AC-034 | Inspect stores | FR-034 | Given two stores records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-035 | Confirm site addresses | FR-035; BR-SIT-03 | A missing Khmer line produces one correction. |
| AC-036 | Inspect site addresses | FR-036 | Given two site addresses records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-037 | Apply site changes | FR-037 | A move to D2 leaves the home in D1. |
| AC-038 | Inspect site changes | FR-038 | Given two site changes records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-039 | Complete site checks | FR-039 | A move after inspection invalidates the old result. |
| AC-040 | Inspect site checks | FR-040 | Given two site checks records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-031 | Verify companies | 2 | BR-SIT-01 | companies | API-SIT-005 | UI-SIT-01 | AC-031 | AT-031 ; TS-016 |
| FR-032 | Inspect companies | 2 | — | companies | API-SIT-001, API-SIT-003 | UI-SIT-01 | AC-032 | AT-032 |
| FR-033 | Check stores | 2 | BR-SIT-02 | stores | API-SIT-010 | UI-SIT-02 | AC-033 | AT-033 ; TS-017 |
| FR-034 | Inspect stores | 2 | — | stores | API-SIT-006, API-SIT-008 | UI-SIT-02 | AC-034 | AT-034 |
| FR-035 | Confirm site addresses | 2 | BR-SIT-03 | site_addresses | API-SIT-015 | UI-SIT-03 | AC-035 | AT-035 ; TS-018 |
| FR-036 | Inspect site addresses | 2 | — | site_addresses | API-SIT-011, API-SIT-013 | UI-SIT-03 | AC-036 | AT-036 |
| FR-037 | Apply site changes | 2 | — | site_changes | API-SIT-020 | UI-SIT-04 | AC-037 | AT-037 ; TS-019 |
| FR-038 | Inspect site changes | 2 | — | site_changes | API-SIT-016, API-SIT-018 | UI-SIT-04 | AC-038 | AT-038 |
| FR-039 | Complete site checks | 2 | — | site_checks | API-SIT-025 | UI-SIT-05 | AC-039 | AT-039 ; TS-020 |
| FR-040 | Inspect site checks | 2 | — | site_checks | API-SIT-021, API-SIT-023 | UI-SIT-05 | AC-040 | AT-040 |

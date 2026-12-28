# M10 Monthly reporting — build brief

- **Required Capabilities:** periods, district totals, monthly rows, report runs, exports
- **Depends on:** LIC
- **Phase:** 4
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-091 | M | Close periods | The system shall use local month boundaries with an exclusive upper limit. **Acceptance:** AC-091 (Section 22). **Trace:** Rules: BR-RPT-01; Tables: periods; API: API-RPT-005; UI: UI-RPT-01 |
| FR-092 | M | Inspect periods | The system shall let the analyst locate periods by record reference and inspect tenants, starts on, ends on within the authorized scope. **Acceptance:** AC-092 (Section 22). **Trace:** Tables: periods; API: API-RPT-001, API-RPT-003; UI: UI-RPT-01 |
| FR-093 | M | Calculate district totals | The system shall group by the district captured at issue time. **Acceptance:** AC-093 (Section 22). **Trace:** Rules: BR-RPT-02; Tables: district_totals; API: API-RPT-010; UI: UI-RPT-02 |
| FR-094 | M | Inspect district totals | The system shall let the analyst locate district totals by record reference and inspect periods, districts, new count, renewal count within the authorized scope. **Acceptance:** AC-094 (Section 22). **Trace:** Tables: district_totals; API: API-RPT-006, API-RPT-008; UI: UI-RPT-02 |
| FR-095 | M | Rank monthly rows | The system shall assign stable descending sequence by source letter ID for legacy comparisons. **Acceptance:** AC-095 (Section 22). **Trace:** Rules: BR-RPT-03; Tables: monthly_rows; API: API-RPT-015; UI: UI-RPT-03 |
| FR-096 | M | Inspect monthly rows | The system shall let the analyst locate monthly rows by record reference and inspect periods, letters, ordinal within the authorized scope. **Acceptance:** AC-096 (Section 22). **Trace:** Tables: monthly_rows; API: API-RPT-011, API-RPT-013; UI: UI-RPT-03 |
| FR-097 | M | Freeze report runs | The system shall record filters and cutoff before producing district summaries. **Acceptance:** AC-097 (Section 22). **Trace:** Tables: report_runs; API: API-RPT-020; UI: UI-RPT-04 |
| FR-098 | M | Inspect report runs | The system shall let the analyst locate report runs by record reference and inspect periods, filter json, as of within the authorized scope. **Acceptance:** AC-098 (Section 22). **Trace:** Tables: report_runs; API: API-RPT-016, API-RPT-018; UI: UI-RPT-04 |
| FR-099 | M | Expire exports | The system shall expire the download grant independently of the report. **Acceptance:** AC-099 (Section 22). **Trace:** Tables: exports; API: API-RPT-025; UI: UI-RPT-05 |
| FR-100 | M | Inspect exports | The system shall let the analyst locate exports by record reference and inspect report runs, object key, valid until within the authorized scope. **Acceptance:** AC-100 (Section 22). **Trace:** Tables: exports; API: API-RPT-021, API-RPT-023; UI: UI-RPT-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-RPT-01 | Periods | Use local month boundaries with an exclusive upper limit. | Analyst records any exception. January 1 at midnight is outside December. |
| BR-RPT-02 | District Totals | Group by the district captured at issue time. | Analyst records any exception. Seven new and three renewals give ten in D1. |
| BR-RPT-03 | Monthly Rows | Assign stable descending sequence by source letter id for legacy comparisons. | Analyst records any exception. IDs 19 and 12 receive ranks 1 and 2. |

## Database tables

### `periods`
_Periods used to use local month boundaries with an exclusive upper limit. Module: M10 Monthly reporting. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for periods. Enforce the same authority on both sides. |
| starts_on | DATE | — | N | — | Starts on for periods. Validate before commit. |
| ends_on | DATE | — | N | — | Ends on for periods. Validate before commit. |

### `district_totals`
_District totals used to group by the district captured at issue time. Module: M10 Monthly reporting. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| period_id | UUID | FK→periods | N | — | Period id for district totals. Enforce the same authority on both sides. |
| district_id | UUID | FK→districts | Y | — | District id for district totals. Enforce the same authority on both sides. |
| new_count | INTEGER | — | N | — | New count for district totals. Validate before commit. |
| renewal_count | INTEGER | — | N | — | Renewal count for district totals. Validate before commit. |

### `monthly_rows`
_Monthly rows used to assign stable descending sequence by source letter ID for legacy comparisons. Module: M10 Monthly reporting. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| period_id | UUID | FK→periods | N | — | Period id for monthly rows. Enforce the same authority on both sides. |
| letter_id | UUID | FK→letters | N | — | Letter id for monthly rows. Enforce the same authority on both sides. |
| ordinal | INTEGER | — | N | — | Ordinal for monthly rows. Validate before commit. |

### `report_runs`
_Report runs used to record filters and cutoff before producing district summaries. Module: M10 Monthly reporting. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| policy_ref | UUID | — | N | — | Policy used for scope and calendar. |
| zone_id | TEXT | — | N | — | Time zone at the report cutoff. |
| jurisdiction_id | UUID | FK→jurisdictions | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| period_id | UUID | FK→periods | N | — | Period id for report runs. Enforce the same authority on both sides. |
| filter_json | JSONB | — | N | — | Filter json for report runs. Validate before commit. |
| as_of | TIMESTAMPTZ | — | N | — | As of for report runs. Validate before commit. |

### `exports`
_Exports used to expire the download grant independently of the report. Module: M10 Monthly reporting. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| report_run_id | UUID | FK→report_runs | N | — | Report run id for exports. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for exports. Preserve source formatting. |
| valid_until | TIMESTAMPTZ | — | N | — | Valid until for exports. Validate before commit. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-RPT-001 | GET | /api/v1/periods | List periods (paged, filtered, sorted, scoped). | rpt.periods:V | Query: page, page_size, sort, filter, q → 200 Page[PeriodListItem]; 401/403/422. |
| API-RPT-002 | POST | /api/v1/periods | Create periods (draft for documents). | rpt.periods:C | PeriodCreate → 201 PeriodRead; 409 DUPLICATE_*, 422. |
| API-RPT-003 | GET | /api/v1/periods/{id} | Get one periods with lines and links. | rpt.periods:V | → 200 PeriodRead; 404. |
| API-RPT-004 | PATCH | /api/v1/periods/{id} | Update periods (draft/editable fields only). | rpt.periods:U | PeriodUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-RPT-005 | POST | /api/v1/periods/{id}/close | Close action on periods. | rpt.periods:M | CloseRequest (row_version, parameters) → 200 PeriodRead; 409 INVALID_STATE, 422. |
| API-RPT-006 | GET | /api/v1/district-totals | List district totals (paged, filtered, sorted, scoped). | rpt.district_totals:V | Query: page, page_size, sort, filter, q → 200 Page[DistrictTotalListItem]; 401/403/422. |
| API-RPT-007 | POST | /api/v1/district-totals | Create district totals (draft for documents). | rpt.district_totals:C | DistrictTotalCreate → 201 DistrictTotalRead; 409 DUPLICATE_*, 422. |
| API-RPT-008 | GET | /api/v1/district-totals/{id} | Get one district totals with lines and links. | rpt.district_totals:V | → 200 DistrictTotalRead; 404. |
| API-RPT-009 | PATCH | /api/v1/district-totals/{id} | Update district totals (draft/editable fields only). | rpt.district_totals:U | DistrictTotalUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-RPT-010 | POST | /api/v1/district-totals/{id}/calculate | Calculate action on district totals. | rpt.district_totals:M | CalculateRequest (row_version, parameters) → 200 DistrictTotalRead / 202 job; 409 INVALID_STATE, 422. |
| API-RPT-011 | GET | /api/v1/monthly-rows | List monthly rows (paged, filtered, sorted, scoped). | rpt.monthly_rows:V | Query: page, page_size, sort, filter, q → 200 Page[MonthlyRowListItem]; 401/403/422. |
| API-RPT-012 | POST | /api/v1/monthly-rows | Create monthly rows (draft for documents). | rpt.monthly_rows:C | MonthlyRowCreate → 201 MonthlyRowRead; 409 DUPLICATE_*, 422. |
| API-RPT-013 | GET | /api/v1/monthly-rows/{id} | Get one monthly rows with lines and links. | rpt.monthly_rows:V | → 200 MonthlyRowRead; 404. |
| API-RPT-014 | PATCH | /api/v1/monthly-rows/{id} | Update monthly rows (draft/editable fields only). | rpt.monthly_rows:U | MonthlyRowUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-RPT-015 | POST | /api/v1/monthly-rows/{id}/rank | Rank action on monthly rows. | rpt.monthly_rows:M | RankRequest (row_version, parameters) → 200 MonthlyRowRead; 409 INVALID_STATE, 422. |
| API-RPT-016 | GET | /api/v1/report-runs | List report runs (paged, filtered, sorted, scoped). | rpt.report_runs:V | Query: page, page_size, sort, filter, q → 200 Page[ReportRunListItem]; 401/403/422. |
| API-RPT-017 | POST | /api/v1/report-runs | Create report runs (draft for documents). | rpt.report_runs:C | ReportRunCreate → 201 ReportRunRead; 409 DUPLICATE_*, 422. |
| API-RPT-018 | GET | /api/v1/report-runs/{id} | Get one report runs with lines and links. | rpt.report_runs:V | → 200 ReportRunRead; 404. |
| API-RPT-019 | PATCH | /api/v1/report-runs/{id} | Update report runs (draft/editable fields only). | rpt.report_runs:U | ReportRunUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-RPT-020 | POST | /api/v1/report-runs/{id}/freeze | Freeze action on report runs. | rpt.report_runs:M | FreezeRequest (row_version, parameters) → 200 ReportRunRead; 409 INVALID_STATE, 422. |
| API-RPT-021 | GET | /api/v1/exports | List exports (paged, filtered, sorted, scoped). | rpt.exports:V | Query: page, page_size, sort, filter, q → 200 Page[ExportListItem]; 401/403/422. |
| API-RPT-022 | POST | /api/v1/exports | Create exports (draft for documents). | rpt.exports:C | ExportCreate → 201 ExportRead; 409 DUPLICATE_*, 422. |
| API-RPT-023 | GET | /api/v1/exports/{id} | Get one exports with lines and links. | rpt.exports:V | → 200 ExportRead; 404. |
| API-RPT-024 | PATCH | /api/v1/exports/{id} | Update exports (draft/editable fields only). | rpt.exports:U | ExportUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-RPT-025 | POST | /api/v1/exports/{id}/expire | Expire action on exports. | rpt.exports:M | ExpireRequest (row_version, parameters) → 200 ExportRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-RPT-01 | Monthly reporting › Periods | /periods | Use local month boundaries with an exclusive upper limit. | Filterable list with detail drawer. Show tenants, starts on, ends on. | Search, inspect, close | rpt.periods: API-RPT-001–005 |
| UI-RPT-02 | Monthly reporting › District Totals | /district-totals | Group by the district captured at issue time. | Filterable list with detail drawer. Show periods, districts, new count, renewal count. | Search, inspect, calculate | rpt.district_totals: API-RPT-006–010 |
| UI-RPT-03 | Monthly reporting › Monthly Rows | /monthly-rows | Assign stable descending sequence by source letter id for legacy comparisons. | Filterable list with detail drawer. Show periods, letters, ordinal. | Search, inspect, rank | rpt.monthly_rows: API-RPT-011–015 |
| UI-RPT-04 | Monthly reporting › Report Runs | /report-runs | Record filters and cutoff before producing district summaries. | Filterable list with detail drawer. Show periods, filter json, as of. | Search, inspect, freeze | rpt.report_runs: API-RPT-016–020 |
| UI-RPT-05 | Monthly reporting › Exports | /exports | Expire the download grant independently of the report. | Filterable list with detail drawer. Show report runs, object key, valid until. | Search, inspect, expire | rpt.exports: API-RPT-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-091 | Close periods | FR-091; BR-RPT-01 | January 1 at midnight is outside December. |
| AC-092 | Inspect periods | FR-092 | Given two periods records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-093 | Calculate district totals | FR-093; BR-RPT-02 | Seven new and three renewals give ten in D1. |
| AC-094 | Inspect district totals | FR-094 | Given two district totals records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-095 | Rank monthly rows | FR-095; BR-RPT-03 | IDs 19 and 12 receive ranks 1 and 2. |
| AC-096 | Inspect monthly rows | FR-096 | Given two monthly rows records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-097 | Freeze report runs | FR-097 | Reopening the frozen run after one new issue shows the original count. |
| AC-098 | Inspect report runs | FR-098 | Given two report runs records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-099 | Expire exports | FR-099 | A 15 minute grant fails at minute 15. |
| AC-100 | Inspect exports | FR-100 | Given two exports records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-091 | Close periods | 4 | BR-RPT-01 | periods | API-RPT-005 | UI-RPT-01 | AC-091 | AT-091 ; TS-046 |
| FR-092 | Inspect periods | 4 | — | periods | API-RPT-001, API-RPT-003 | UI-RPT-01 | AC-092 | AT-092 |
| FR-093 | Calculate district totals | 4 | BR-RPT-02 | district_totals | API-RPT-010 | UI-RPT-02 | AC-093 | AT-093 ; TS-047 |
| FR-094 | Inspect district totals | 4 | — | district_totals | API-RPT-006, API-RPT-008 | UI-RPT-02 | AC-094 | AT-094 |
| FR-095 | Rank monthly rows | 4 | BR-RPT-03 | monthly_rows | API-RPT-015 | UI-RPT-03 | AC-095 | AT-095 ; TS-048 |
| FR-096 | Inspect monthly rows | 4 | — | monthly_rows | API-RPT-011, API-RPT-013 | UI-RPT-03 | AC-096 | AT-096 |
| FR-097 | Freeze report runs | 4 | — | report_runs | API-RPT-020 | UI-RPT-04 | AC-097 | AT-097 ; TS-049 |
| FR-098 | Inspect report runs | 4 | — | report_runs | API-RPT-016, API-RPT-018 | UI-RPT-04 | AC-098 | AT-098 |
| FR-099 | Expire exports | 4 | — | exports | API-RPT-025 | UI-RPT-05 | AC-099 | AT-099 ; TS-050 |
| FR-100 | Inspect exports | 4 | — | exports | API-RPT-021, API-RPT-023 | UI-RPT-05 | AC-100 | AT-100 |

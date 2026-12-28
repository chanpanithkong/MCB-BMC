# M02 Administrative geography — build brief

- **Required Capabilities:** provinces, districts, communes, villages, geo changes
- **Depends on:** IAM
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-011 | M | Publish provinces | The system shall retain source branch codes including leading zeros. **Acceptance:** AC-011 (Section 22). **Trace:** Rules: BR-GEO-01; Tables: provinces; API: API-GEO-005; UI: UI-GEO-01 |
| FR-012 | M | Inspect provinces | The system shall let the registrar locate provinces by record reference and inspect tenants, branch code, name kh, name en within the authorized scope. **Acceptance:** AC-012 (Section 22). **Trace:** Tables: provinces; API: API-GEO-001, API-GEO-003; UI: UI-GEO-01 |
| FR-013 | M | Validate districts | The system shall filter districts by the selected parent province. **Acceptance:** AC-013 (Section 22). **Trace:** Rules: BR-GEO-02; Tables: districts; API: API-GEO-010; UI: UI-GEO-02 |
| FR-014 | M | Inspect districts | The system shall let the registrar locate districts by record reference and inspect provinces, district code, name kh, name en within the authorized scope. **Acceptance:** AC-014 (Section 22). **Trace:** Tables: districts; API: API-GEO-006, API-GEO-008; UI: UI-GEO-02 |
| FR-015 | M | Verify communes | The system shall reject a commune outside the selected district. **Acceptance:** AC-015 (Section 22). **Trace:** Rules: BR-GEO-03; Tables: communes; API: API-GEO-015; UI: UI-GEO-03 |
| FR-016 | M | Inspect communes | The system shall let the registrar locate communes by record reference and inspect districts, commune code, name kh, name en within the authorized scope. **Acceptance:** AC-016 (Section 22). **Trace:** Tables: communes; API: API-GEO-011, API-GEO-013; UI: UI-GEO-03 |
| FR-017 | M | Resolve villages | The system shall distinguish duplicate village names by commune and source ID. **Acceptance:** AC-017 (Section 22). **Trace:** Tables: villages; API: API-GEO-020; UI: UI-GEO-04 |
| FR-018 | M | Inspect villages | The system shall let the registrar locate villages by record reference and inspect communes, village code, name kh, name en within the authorized scope. **Acceptance:** AC-018 (Section 22). **Trace:** Tables: villages; API: API-GEO-016, API-GEO-018; UI: UI-GEO-04 |
| FR-019 | M | Apply geo changes | The system shall preserve issued address snapshots when a locality changes name. **Acceptance:** AC-019 (Section 22). **Trace:** Tables: geo_changes; API: API-GEO-025; UI: UI-GEO-05 |
| FR-020 | M | Inspect geo changes | The system shall let the registrar locate geo changes by record reference and inspect villages, effective on, reason within the authorized scope. **Acceptance:** AC-020 (Section 22). **Trace:** Tables: geo_changes; API: API-GEO-021, API-GEO-023; UI: UI-GEO-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-GEO-01 | Provinces | Retain source branch codes including leading zeros. | Registrar records any exception. Code 02 survives export and import unchanged. |
| BR-GEO-02 | Districts | Filter districts by the selected parent province. | Registrar records any exception. Choosing P2 removes D1 of P1. |
| BR-GEO-03 | Communes | Reject a commune outside the selected district. | Registrar records any exception. C1 under D1 cannot be saved under D2. |

## Database tables

### `provinces`
_Provinces used to retain source branch codes including leading zeros. Module: M02 Administrative geography. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for provinces. Enforce the same authority on both sides. |
| branch_code | TEXT | IDX | N | — | Branch code for provinces. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for provinces. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for provinces. Preserve source formatting. |

### `districts`
_Districts used to filter districts by the selected parent province. Module: M02 Administrative geography. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| province_id | UUID | FK→provinces | N | — | Province id for districts. Enforce the same authority on both sides. |
| district_code | TEXT | IDX | N | — | District code for districts. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for districts. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for districts. Preserve source formatting. |

### `communes`
_Communes used to reject a commune outside the selected district. Module: M02 Administrative geography. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| district_id | UUID | FK→districts | N | — | District id for communes. Enforce the same authority on both sides. |
| commune_code | TEXT | IDX | N | — | Commune code for communes. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for communes. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for communes. Preserve source formatting. |

### `villages`
_Villages used to distinguish duplicate village names by commune and source ID. Module: M02 Administrative geography. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| commune_id | UUID | FK→communes | N | — | Commune id for villages. Enforce the same authority on both sides. |
| village_code | TEXT | IDX | N | — | Village code for villages. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for villages. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for villages. Preserve source formatting. |

### `geo_changes`
_Geo changes used to preserve issued address snapshots when a locality changes name. Module: M02 Administrative geography. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| village_id | UUID | FK→villages | N | — | Village id for geo changes. Enforce the same authority on both sides. |
| effective_on | DATE | — | N | — | Effective on for geo changes. Validate before commit. |
| reason | TEXT | — | N | — | Reason for geo changes. Preserve source formatting. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-GEO-001 | GET | /api/v1/provinces | List provinces (paged, filtered, sorted, scoped). | geo.provinces:V | Query: page, page_size, sort, filter, q → 200 Page[ProvinceListItem]; 401/403/422. |
| API-GEO-002 | POST | /api/v1/provinces | Create provinces (draft for documents). | geo.provinces:C | ProvinceCreate → 201 ProvinceRead; 409 DUPLICATE_*, 422. |
| API-GEO-003 | GET | /api/v1/provinces/{id} | Get one provinces with lines and links. | geo.provinces:V | → 200 ProvinceRead; 404. |
| API-GEO-004 | PATCH | /api/v1/provinces/{id} | Update provinces (draft/editable fields only). | geo.provinces:U | ProvinceUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GEO-005 | POST | /api/v1/provinces/{id}/publish | Publish action on provinces. | geo.provinces:M | PublishRequest (row_version, parameters) → 200 ProvinceRead; 409 INVALID_STATE, 422. |
| API-GEO-006 | GET | /api/v1/districts | List districts (paged, filtered, sorted, scoped). | geo.districts:V | Query: page, page_size, sort, filter, q → 200 Page[DistrictListItem]; 401/403/422. |
| API-GEO-007 | POST | /api/v1/districts | Create districts (draft for documents). | geo.districts:C | DistrictCreate → 201 DistrictRead; 409 DUPLICATE_*, 422. |
| API-GEO-008 | GET | /api/v1/districts/{id} | Get one districts with lines and links. | geo.districts:V | → 200 DistrictRead; 404. |
| API-GEO-009 | PATCH | /api/v1/districts/{id} | Update districts (draft/editable fields only). | geo.districts:U | DistrictUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GEO-010 | POST | /api/v1/districts/{id}/validate | Validate action on districts. | geo.districts:M | ValidateRequest (row_version, parameters) → 200 DistrictRead; 409 INVALID_STATE, 422. |
| API-GEO-011 | GET | /api/v1/communes | List communes (paged, filtered, sorted, scoped). | geo.communes:V | Query: page, page_size, sort, filter, q → 200 Page[CommuneListItem]; 401/403/422. |
| API-GEO-012 | POST | /api/v1/communes | Create communes (draft for documents). | geo.communes:C | CommuneCreate → 201 CommuneRead; 409 DUPLICATE_*, 422. |
| API-GEO-013 | GET | /api/v1/communes/{id} | Get one communes with lines and links. | geo.communes:V | → 200 CommuneRead; 404. |
| API-GEO-014 | PATCH | /api/v1/communes/{id} | Update communes (draft/editable fields only). | geo.communes:U | CommuneUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GEO-015 | POST | /api/v1/communes/{id}/verify | Verify action on communes. | geo.communes:M | VerifyRequest (row_version, parameters) → 200 CommuneRead; 409 INVALID_STATE, 422. |
| API-GEO-016 | GET | /api/v1/villages | List villages (paged, filtered, sorted, scoped). | geo.villages:V | Query: page, page_size, sort, filter, q → 200 Page[VillageListItem]; 401/403/422. |
| API-GEO-017 | POST | /api/v1/villages | Create villages (draft for documents). | geo.villages:C | VillageCreate → 201 VillageRead; 409 DUPLICATE_*, 422. |
| API-GEO-018 | GET | /api/v1/villages/{id} | Get one villages with lines and links. | geo.villages:V | → 200 VillageRead; 404. |
| API-GEO-019 | PATCH | /api/v1/villages/{id} | Update villages (draft/editable fields only). | geo.villages:U | VillageUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GEO-020 | POST | /api/v1/villages/{id}/resolve | Resolve action on villages. | geo.villages:M | ResolveRequest (row_version, parameters) → 200 VillageRead; 409 INVALID_STATE, 422. |
| API-GEO-021 | GET | /api/v1/geo-changes | List geo changes (paged, filtered, sorted, scoped). | geo.geo_changes:V | Query: page, page_size, sort, filter, q → 200 Page[GeoChangeListItem]; 401/403/422. |
| API-GEO-022 | POST | /api/v1/geo-changes | Create geo changes (draft for documents). | geo.geo_changes:C | GeoChangeCreate → 201 GeoChangeRead; 409 DUPLICATE_*, 422. |
| API-GEO-023 | GET | /api/v1/geo-changes/{id} | Get one geo changes with lines and links. | geo.geo_changes:V | → 200 GeoChangeRead; 404. |
| API-GEO-024 | PATCH | /api/v1/geo-changes/{id} | Update geo changes (draft/editable fields only). | geo.geo_changes:U | GeoChangeUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GEO-025 | POST | /api/v1/geo-changes/{id}/apply | Apply action on geo changes. | geo.geo_changes:M | ApplyRequest (row_version, parameters) → 200 GeoChangeRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-GEO-01 | Administrative geography › Provinces | /provinces | Retain source branch codes including leading zeros. | Filterable list with detail drawer. Show tenants, branch code, name kh, name en. | Search, inspect, publish | geo.provinces: API-GEO-001–005 |
| UI-GEO-02 | Administrative geography › Districts | /districts | Filter districts by the selected parent province. | Filterable list with detail drawer. Show provinces, district code, name kh, name en. | Search, inspect, validate | geo.districts: API-GEO-006–010 |
| UI-GEO-03 | Administrative geography › Communes | /communes | Reject a commune outside the selected district. | Filterable list with detail drawer. Show districts, commune code, name kh, name en. | Search, inspect, verify | geo.communes: API-GEO-011–015 |
| UI-GEO-04 | Administrative geography › Villages | /villages | Distinguish duplicate village names by commune and source id. | Filterable list with detail drawer. Show communes, village code, name kh, name en. | Search, inspect, resolve | geo.villages: API-GEO-016–020 |
| UI-GEO-05 | Administrative geography › Geo Changes | /geo-changes | Preserve issued address snapshots when a locality changes name. | Filterable list with detail drawer. Show villages, effective on, reason. | Search, inspect, apply | geo.geo_changes: API-GEO-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-011 | Publish provinces | FR-011; BR-GEO-01 | Code 02 survives export and import unchanged. |
| AC-012 | Inspect provinces | FR-012 | Given two provinces records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-013 | Validate districts | FR-013; BR-GEO-02 | Choosing P2 removes D1 of P1. |
| AC-014 | Inspect districts | FR-014 | Given two districts records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-015 | Verify communes | FR-015; BR-GEO-03 | C1 under D1 cannot be saved under D2. |
| AC-016 | Inspect communes | FR-016 | Given two communes records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-017 | Resolve villages | FR-017 | Two same-name villages show two parent paths. |
| AC-018 | Inspect villages | FR-018 | Given two villages records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-019 | Apply geo changes | FR-019 | A 2026 reprint retains the original village after a 2027 rename. |
| AC-020 | Inspect geo changes | FR-020 | Given two geo changes records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-011 | Publish provinces | 1 | BR-GEO-01 | provinces | API-GEO-005 | UI-GEO-01 | AC-011 | AT-011 ; TS-006 |
| FR-012 | Inspect provinces | 1 | — | provinces | API-GEO-001, API-GEO-003 | UI-GEO-01 | AC-012 | AT-012 |
| FR-013 | Validate districts | 1 | BR-GEO-02 | districts | API-GEO-010 | UI-GEO-02 | AC-013 | AT-013 ; TS-007 |
| FR-014 | Inspect districts | 1 | — | districts | API-GEO-006, API-GEO-008 | UI-GEO-02 | AC-014 | AT-014 |
| FR-015 | Verify communes | 1 | BR-GEO-03 | communes | API-GEO-015 | UI-GEO-03 | AC-015 | AT-015 ; TS-008 |
| FR-016 | Inspect communes | 1 | — | communes | API-GEO-011, API-GEO-013 | UI-GEO-03 | AC-016 | AT-016 |
| FR-017 | Resolve villages | 1 | — | villages | API-GEO-020 | UI-GEO-04 | AC-017 | AT-017 ; TS-009 |
| FR-018 | Inspect villages | 1 | — | villages | API-GEO-016, API-GEO-018 | UI-GEO-04 | AC-018 | AT-018 |
| FR-019 | Apply geo changes | 1 | — | geo_changes | API-GEO-025 | UI-GEO-05 | AC-019 | AT-019 ; TS-010 |
| FR-020 | Inspect geo changes | 1 | — | geo_changes | API-GEO-021, API-GEO-023 | UI-GEO-05 | AC-020 | AT-020 |

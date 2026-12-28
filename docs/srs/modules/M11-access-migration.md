# M11 Access migration — build brief

- **Required Capabilities:** batches, source rows, crosswalks, exceptions, reconciliations
- **Depends on:** IAM, GEO
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-101 | M | Stage batches | The system shall recognize a previously staged Access snapshot by digest. **Acceptance:** AC-101 (Section 22). **Trace:** Rules: BR-MIG-01; Tables: batches; API: API-MIG-005; UI: UI-MIG-01 |
| FR-102 | M | Inspect batches | The system shall let the migration lead locate batches by record reference and inspect tenants, file digest, captured at within the authorized scope. **Acceptance:** AC-102 (Section 22). **Trace:** Tables: batches; API: API-MIG-001, API-MIG-003; UI: UI-MIG-01 |
| FR-103 | M | Classify source rows | The system shall separate zero status from a verified approval. **Acceptance:** AC-103 (Section 22). **Trace:** Rules: BR-MIG-02; Tables: source_rows; API: API-MIG-009; UI: UI-MIG-02 |
| FR-104 | M | Inspect source rows | The system shall let the migration lead locate source rows by record reference and inspect batches, table name, source key, row digest within the authorized scope. **Acceptance:** AC-104 (Section 22). **Trace:** Tables: source_rows; API: API-MIG-006, API-MIG-008; UI: UI-MIG-02 |
| FR-105 | M | Bind crosswalks | The system shall namespace each source key by table before assigning UUIDs. **Acceptance:** AC-105 (Section 22). **Trace:** Rules: BR-MIG-03; Tables: crosswalks; API: API-MIG-014; UI: UI-MIG-03 |
| FR-106 | M | Inspect crosswalks | The system shall let the migration lead locate crosswalks by record reference and inspect source rows, target id, target table within the authorized scope. **Acceptance:** AC-106 (Section 22). **Trace:** Tables: crosswalks; API: API-MIG-010, API-MIG-012; UI: UI-MIG-03 |
| FR-107 | M | Resolve exceptions | The system shall quarantine a broken reference without inventing a customer. **Acceptance:** AC-107 (Section 22). **Trace:** Tables: exceptions; API: API-MIG-019; UI: UI-MIG-04 |
| FR-108 | M | Inspect exceptions | The system shall let the migration lead locate exceptions by record reference and inspect source rows, reason, resolution within the authorized scope. **Acceptance:** AC-108 (Section 22). **Trace:** Tables: exceptions; API: API-MIG-015, API-MIG-017; UI: UI-MIG-04 |
| FR-109 | M | Signoff reconciliations | The system shall balance imported and held rows for each source table. **Acceptance:** AC-109 (Section 22). **Trace:** Tables: reconciliations; API: API-MIG-024; UI: UI-MIG-05 |
| FR-110 | M | Inspect reconciliations | The system shall let the migration lead locate reconciliations by record reference and inspect batches, table name, loaded count, held count within the authorized scope. **Acceptance:** AC-110 (Section 22). **Trace:** Tables: reconciliations; API: API-MIG-020, API-MIG-022; UI: UI-MIG-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-MIG-01 | Batches | Recognize a previously staged access snapshot by digest. | Migration lead records any exception. A second upload of the same bytes creates no second batch. |
| BR-MIG-02 | Source Rows | Separate zero status from a verified approval. | Migration lead records any exception. 114 zero-status rows produce zero inferred approvals. |
| BR-MIG-03 | Crosswalks | Namespace each source key by table before assigning uuids. | Migration lead records any exception. Customer cid 4 and commune cid 4 remain distinct. |

## Database tables

### `batches`
_Batches used to recognize a previously staged Access snapshot by digest. Module: M11 Access migration. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for batches. Enforce the same authority on both sides. |
| file_digest | TEXT | — | N | — | File digest for batches. Preserve source formatting. |
| captured_at | TIMESTAMPTZ | — | N | — | Captured at for batches. Validate before commit. |

### `source_rows`
_Source rows used to separate zero status from a verified approval. Module: M11 Access migration. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| batch_id | UUID | FK→batches | N | — | Batch id for source rows. Enforce the same authority on both sides. |
| table_name | TEXT | — | N | — | Table name for source rows. Preserve source formatting. |
| source_key | TEXT | — | N | — | Source key for source rows. Preserve source formatting. |
| row_digest | TEXT | — | N | — | Row digest for source rows. Preserve source formatting. |

### `crosswalks`
_Crosswalks used to namespace each source key by table before assigning UUIDs. Module: M11 Access migration. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| source_row_id | UUID | FK→source_rows | N | — | Source row id for crosswalks. Enforce the same authority on both sides. |
| target_id | TEXT | — | N | — | Target id for crosswalks. Preserve source formatting. |
| target_table | TEXT | — | N | — | Target table for crosswalks. Preserve source formatting. |

### `exceptions`
_Exceptions used to quarantine a broken reference without inventing a customer. Module: M11 Access migration. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| source_row_id | UUID | FK→source_rows | N | — | Source row id for exceptions. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for exceptions. Preserve source formatting. |
| resolution | TEXT | — | N | — | Resolution for exceptions. Preserve source formatting. |

### `reconciliations`
_Reconciliations used to balance imported and held rows for each source table. Module: M11 Access migration. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| batch_id | UUID | FK→batches | N | — | Batch id for reconciliations. Enforce the same authority on both sides. |
| table_name | TEXT | — | N | — | Table name for reconciliations. Preserve source formatting. |
| loaded_count | INTEGER | — | N | — | Loaded count for reconciliations. Validate before commit. |
| held_count | INTEGER | — | N | — | Held count for reconciliations. Validate before commit. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-MIG-001 | GET | /api/v1/batches | List batches (paged, filtered, sorted, scoped). | mig.batches:V | Query: page, page_size, sort, filter, q → 200 Page[BatcheListItem]; 401/403/422. |
| API-MIG-002 | POST | /api/v1/batches | Create batches (draft for documents). | mig.batches:C | BatcheCreate → 201 BatcheRead; 409 DUPLICATE_*, 422. |
| API-MIG-003 | GET | /api/v1/batches/{id} | Get one batches with lines and links. | mig.batches:V | → 200 BatcheRead; 404. |
| API-MIG-004 | PATCH | /api/v1/batches/{id} | Update batches (draft/editable fields only). | mig.batches:U | BatcheUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-MIG-005 | POST | /api/v1/batches/{id}/stage | Stage action on batches. | mig.batches:M | StageRequest (row_version, parameters) → 200 BatcheRead; 409 INVALID_STATE, 422. |
| API-MIG-006 | GET | /api/v1/source-rows | List source rows (paged, filtered, sorted, scoped). | mig.source_rows:V | Query: page, page_size, sort, filter, q → 200 Page[SourceRowListItem]; 401/403/422. |
| API-MIG-007 | POST | /api/v1/source-rows | Create source rows (draft for documents). | mig.source_rows:C | SourceRowCreate → 201 SourceRowRead; 409 DUPLICATE_*, 422. |
| API-MIG-008 | GET | /api/v1/source-rows/{id} | Get one source rows with lines and links. | mig.source_rows:V | → 200 SourceRowRead; 404. |
| API-MIG-009 | POST | /api/v1/source-rows/{id}/classify | Classify action on source rows. | mig.source_rows:M | ClassifyRequest (row_version, parameters) → 200 SourceRowRead; 409 INVALID_STATE, 422. |
| API-MIG-010 | GET | /api/v1/crosswalks | List crosswalks (paged, filtered, sorted, scoped). | mig.crosswalks:V | Query: page, page_size, sort, filter, q → 200 Page[CrosswalkListItem]; 401/403/422. |
| API-MIG-011 | POST | /api/v1/crosswalks | Create crosswalks (draft for documents). | mig.crosswalks:C | CrosswalkCreate → 201 CrosswalkRead; 409 DUPLICATE_*, 422. |
| API-MIG-012 | GET | /api/v1/crosswalks/{id} | Get one crosswalks with lines and links. | mig.crosswalks:V | → 200 CrosswalkRead; 404. |
| API-MIG-013 | PATCH | /api/v1/crosswalks/{id} | Update crosswalks (draft/editable fields only). | mig.crosswalks:U | CrosswalkUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-MIG-014 | POST | /api/v1/crosswalks/{id}/bind | Bind action on crosswalks. | mig.crosswalks:M | BindRequest (row_version, parameters) → 200 CrosswalkRead; 409 INVALID_STATE, 422. |
| API-MIG-015 | GET | /api/v1/exceptions | List exceptions (paged, filtered, sorted, scoped). | mig.exceptions:V | Query: page, page_size, sort, filter, q → 200 Page[ExceptionListItem]; 401/403/422. |
| API-MIG-016 | POST | /api/v1/exceptions | Create exceptions (draft for documents). | mig.exceptions:C | ExceptionCreate → 201 ExceptionRead; 409 DUPLICATE_*, 422. |
| API-MIG-017 | GET | /api/v1/exceptions/{id} | Get one exceptions with lines and links. | mig.exceptions:V | → 200 ExceptionRead; 404. |
| API-MIG-018 | PATCH | /api/v1/exceptions/{id} | Update exceptions (draft/editable fields only). | mig.exceptions:U | ExceptionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-MIG-019 | POST | /api/v1/exceptions/{id}/resolve | Resolve action on exceptions. | mig.exceptions:M | ResolveRequest (row_version, parameters) → 200 ExceptionRead; 409 INVALID_STATE, 422. |
| API-MIG-020 | GET | /api/v1/reconciliations | List reconciliations (paged, filtered, sorted, scoped). | mig.reconciliations:V | Query: page, page_size, sort, filter, q → 200 Page[ReconciliationListItem]; 401/403/422. |
| API-MIG-021 | POST | /api/v1/reconciliations | Create reconciliations (draft for documents). | mig.reconciliations:C | ReconciliationCreate → 201 ReconciliationRead; 409 DUPLICATE_*, 422. |
| API-MIG-022 | GET | /api/v1/reconciliations/{id} | Get one reconciliations with lines and links. | mig.reconciliations:V | → 200 ReconciliationRead; 404. |
| API-MIG-023 | PATCH | /api/v1/reconciliations/{id} | Update reconciliations (draft/editable fields only). | mig.reconciliations:U | ReconciliationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-MIG-024 | POST | /api/v1/reconciliations/{id}/signoff | Signoff action on reconciliations. | mig.reconciliations:M | SignoffRequest (row_version, parameters) → 200 ReconciliationRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-MIG-01 | Access migration › Batches | /batches | Recognize a previously staged access snapshot by digest. | Filterable list with detail drawer. Show tenants, file digest, captured at. | Search, inspect, stage | mig.batches: API-MIG-001–005 |
| UI-MIG-02 | Access migration › Source Rows | /source-rows | Separate zero status from a verified approval. | Filterable list with detail drawer. Show batches, table name, source key, row digest. | Search, inspect, classify | mig.source_rows: API-MIG-006–009 |
| UI-MIG-03 | Access migration › Crosswalks | /crosswalks | Namespace each source key by table before assigning uuids. | Filterable list with detail drawer. Show source rows, target id, target table. | Search, inspect, bind | mig.crosswalks: API-MIG-010–014 |
| UI-MIG-04 | Access migration › Exceptions | /exceptions | Quarantine a broken reference without inventing a customer. | Filterable list with detail drawer. Show source rows, reason, resolution. | Search, inspect, resolve | mig.exceptions: API-MIG-015–019 |
| UI-MIG-05 | Access migration › Reconciliations | /reconciliations | Balance imported and held rows for each source table. | Filterable list with detail drawer. Show batches, table name, loaded count, held count. | Search, inspect, signoff | mig.reconciliations: API-MIG-020–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-101 | Stage batches | FR-101; BR-MIG-01 | A second upload of the same bytes creates no second batch. |
| AC-102 | Inspect batches | FR-102 | Given two batches records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-103 | Classify source rows | FR-103; BR-MIG-02 | 114 zero-status rows produce zero inferred approvals. |
| AC-104 | Inspect source rows | FR-104 | Given two source rows records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-105 | Bind crosswalks | FR-105; BR-MIG-03 | Customer cid 4 and commune cid 4 remain distinct. |
| AC-106 | Inspect crosswalks | FR-106 | Given two crosswalks records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-107 | Resolve exceptions | FR-107 | An unknown cid creates one exception and no issued letter. |
| AC-108 | Inspect exceptions | FR-108 | Given two exceptions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-109 | Signoff reconciliations | FR-109 | 112 loaded plus 2 held reconcile to 114. |
| AC-110 | Inspect reconciliations | FR-110 | Given two reconciliations records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-101 | Stage batches | 1 | BR-MIG-01 | batches | API-MIG-005 | UI-MIG-01 | AC-101 | AT-101 ; TS-051 |
| FR-102 | Inspect batches | 1 | — | batches | API-MIG-001, API-MIG-003 | UI-MIG-01 | AC-102 | AT-102 |
| FR-103 | Classify source rows | 1 | BR-MIG-02 | source_rows | API-MIG-009 | UI-MIG-02 | AC-103 | AT-103 ; TS-052 |
| FR-104 | Inspect source rows | 1 | — | source_rows | API-MIG-006, API-MIG-008 | UI-MIG-02 | AC-104 | AT-104 |
| FR-105 | Bind crosswalks | 1 | BR-MIG-03 | crosswalks | API-MIG-014 | UI-MIG-03 | AC-105 | AT-105 ; TS-053 |
| FR-106 | Inspect crosswalks | 1 | — | crosswalks | API-MIG-010, API-MIG-012 | UI-MIG-03 | AC-106 | AT-106 |
| FR-107 | Resolve exceptions | 1 | — | exceptions | API-MIG-019 | UI-MIG-04 | AC-107 | AT-107 ; TS-054 |
| FR-108 | Inspect exceptions | 1 | — | exceptions | API-MIG-015, API-MIG-017 | UI-MIG-04 | AC-108 | AT-108 |
| FR-109 | Signoff reconciliations | 1 | — | reconciliations | API-MIG-024 | UI-MIG-05 | AC-109 | AT-109 ; TS-055 |
| FR-110 | Inspect reconciliations | 1 | — | reconciliations | API-MIG-020, API-MIG-022 | UI-MIG-05 | AC-110 | AT-110 |

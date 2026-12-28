# M09 Document production — build brief

- **Required Capabilities:** templates, certificates, receipts, print jobs, reprints
- **Depends on:** LIC
- **Phase:** 4
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-081 | M | Publish templates | The system shall distinguish new requests from renewal forms by template code. **Acceptance:** AC-081 (Section 22). **Trace:** Rules: BR-DOC-01; Tables: templates; API: API-DOC-005; UI: UI-DOC-01 |
| FR-082 | M | Inspect templates | The system shall let the registrar locate templates by record reference and inspect tenants, form kind, locale, revision no within the authorized scope. **Acceptance:** AC-082 (Section 22). **Trace:** Tables: templates; API: API-DOC-001, API-DOC-003; UI: UI-DOC-01 |
| FR-083 | M | Render certificates | The system shall produce a certificate only from a sealed letter and approved layout. **Acceptance:** AC-083 (Section 22). **Trace:** Rules: BR-DOC-02; Tables: certificates; API: API-DOC-010; UI: UI-DOC-02 |
| FR-084 | M | Inspect certificates | The system shall let the registrar locate certificates by record reference and inspect letters, templates, object key, digest within the authorized scope. **Acceptance:** AC-084 (Section 22). **Trace:** Tables: certificates; API: API-DOC-006, API-DOC-008; UI: UI-DOC-02 |
| FR-085 | M | Record receipts | The system shall distinguish an acknowledgement from a payment receipt. **Acceptance:** AC-085 (Section 22). **Trace:** Rules: BR-DOC-03; Tables: receipts; API: API-DOC-015; UI: UI-DOC-03 |
| FR-086 | M | Inspect receipts | The system shall let the registrar locate receipts by record reference and inspect applications, receipt no, amount, currency, receipt kind within the authorized scope. **Acceptance:** AC-086 (Section 22). **Trace:** Tables: receipts; API: API-DOC-011, API-DOC-013; UI: UI-DOC-03 |
| FR-087 | M | Release print jobs | The system shall restrict printing to approved versions and record copy count. **Acceptance:** AC-087 (Section 22). **Trace:** Tables: print_jobs; API: API-DOC-020; UI: UI-DOC-04 |
| FR-088 | M | Inspect print jobs | The system shall let the registrar locate print jobs by record reference and inspect templates, object key, copies within the authorized scope. **Acceptance:** AC-088 (Section 22). **Trace:** Tables: print_jobs; API: API-DOC-016, API-DOC-018; UI: UI-DOC-04 |
| FR-089 | M | Approve reprints | The system shall require a reason and mark duplicate copies visibly. **Acceptance:** AC-089 (Section 22). **Trace:** Tables: reprints; API: API-DOC-025; UI: UI-DOC-05 |
| FR-090 | M | Inspect reprints | The system shall let the registrar locate reprints by record reference and inspect print jobs, reason, requested by within the authorized scope. **Acceptance:** AC-090 (Section 22). **Trace:** Tables: reprints; API: API-DOC-021, API-DOC-023; UI: UI-DOC-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-DOC-01 | Templates | Distinguish new requests from renewal forms by template code. | Registrar records any exception. A renewal selects the old-licence request layout. |
| BR-DOC-02 | Certificates | Produce a certificate only from a sealed letter and approved layout. | Registrar records any exception. An unsealed letter produces no PDF. |
| BR-DOC-03 | Receipts | Distinguish an acknowledgement from a payment receipt. | Registrar records any exception. An acknowledgement has no monetary amount. |

## Database tables

### `templates`
_Templates used to distinguish new requests from renewal forms by template code. Module: M09 Document production. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| paper_format | TEXT | — | N | — | Page size approved with this revision. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for templates. Enforce the same authority on both sides. |
| form_kind | TEXT | — | N | — | Form kind for templates. Preserve source formatting. |
| locale | TEXT | — | N | — | Locale for templates. Preserve source formatting. |
| revision_no | INTEGER | IDX | N | — | Revision no for templates. Validate before commit. |

### `certificates`
_Certificates used to produce a certificate only from a sealed letter and approved layout. Module: M09 Document production. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for certificates. Enforce the same authority on both sides. |
| template_id | UUID | FK→templates | N | — | Template id for certificates. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for certificates. Preserve source formatting. |
| digest | TEXT | — | N | — | Digest for certificates. Preserve source formatting. |

### `receipts`
_Receipts used to distinguish an acknowledgement from a payment receipt. Module: M09 Document production. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| currency_rule_id | UUID | FK→currency_rules | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| application_id | UUID | FK→applications | N | — | Application id for receipts. Enforce the same authority on both sides. |
| receipt_no | TEXT | IDX | N | — | Receipt no for receipts. Preserve source formatting. |
| original_amount | NUMERIC(24,8) | — | Y | — | Input before currency rounding. |
| amount | NUMERIC(18,4) | — | Y | — | Amount for receipts. Validate before commit. |
| currency | TEXT | — | Y | — | Currency for receipts. Preserve source formatting. |
| receipt_kind | TEXT | — | N | — | Receipt kind for receipts. Preserve source formatting. |

### `print_jobs`
_Print jobs used to restrict printing to approved versions and record copy count. Module: M09 Document production. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| template_id | UUID | FK→templates | N | — | Template id for print jobs. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for print jobs. Preserve source formatting. |
| copies | INTEGER | — | N | — | Copies for print jobs. Validate before commit. |

### `reprints`
_Reprints used to require a reason and mark duplicate copies visibly. Module: M09 Document production. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| print_job_id | UUID | FK→print_jobs | N | — | Print job id for reprints. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for reprints. Preserve source formatting. |
| requested_by | TEXT | — | N | — | Requested by for reprints. Preserve source formatting. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-DOC-001 | GET | /api/v1/templates | List templates (paged, filtered, sorted, scoped). | doc.templates:V | Query: page, page_size, sort, filter, q → 200 Page[TemplateListItem]; 401/403/422. |
| API-DOC-002 | POST | /api/v1/templates | Create templates (draft for documents). | doc.templates:C | TemplateCreate → 201 TemplateRead; 409 DUPLICATE_*, 422. |
| API-DOC-003 | GET | /api/v1/templates/{id} | Get one templates with lines and links. | doc.templates:V | → 200 TemplateRead; 404. |
| API-DOC-004 | PATCH | /api/v1/templates/{id} | Update templates (draft/editable fields only). | doc.templates:U | TemplateUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-DOC-005 | POST | /api/v1/templates/{id}/publish | Publish action on templates. | doc.templates:M | PublishRequest (row_version, parameters) → 200 TemplateRead; 409 INVALID_STATE, 422. |
| API-DOC-006 | GET | /api/v1/certificates | List certificates (paged, filtered, sorted, scoped). | doc.certificates:V | Query: page, page_size, sort, filter, q → 200 Page[CertificateListItem]; 401/403/422. |
| API-DOC-007 | POST | /api/v1/certificates | Create certificates (draft for documents). | doc.certificates:C | CertificateCreate → 201 CertificateRead; 409 DUPLICATE_*, 422. |
| API-DOC-008 | GET | /api/v1/certificates/{id} | Get one certificates with lines and links. | doc.certificates:V | → 200 CertificateRead; 404. |
| API-DOC-009 | PATCH | /api/v1/certificates/{id} | Update certificates (draft/editable fields only). | doc.certificates:U | CertificateUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-DOC-010 | POST | /api/v1/certificates/{id}/render | Render action on certificates. | doc.certificates:M | RenderRequest (row_version, parameters) → 200 CertificateRead / 202 job; 409 INVALID_STATE, 422. |
| API-DOC-011 | GET | /api/v1/receipts | List receipts (paged, filtered, sorted, scoped). | doc.receipts:V | Query: page, page_size, sort, filter, q → 200 Page[ReceiptListItem]; 401/403/422. |
| API-DOC-012 | POST | /api/v1/receipts | Create receipts (draft for documents). | doc.receipts:C | ReceiptCreate → 201 ReceiptRead; 409 DUPLICATE_*, 422. |
| API-DOC-013 | GET | /api/v1/receipts/{id} | Get one receipts with lines and links. | doc.receipts:V | → 200 ReceiptRead; 404. |
| API-DOC-014 | PATCH | /api/v1/receipts/{id} | Update receipts (draft/editable fields only). | doc.receipts:U | ReceiptUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-DOC-015 | POST | /api/v1/receipts/{id}/record | Record action on receipts. | doc.receipts:M | RecordRequest (row_version, parameters) → 200 ReceiptRead; 409 INVALID_STATE, 422. |
| API-DOC-016 | GET | /api/v1/print-jobs | List print jobs (paged, filtered, sorted, scoped). | doc.print_jobs:V | Query: page, page_size, sort, filter, q → 200 Page[PrintJobListItem]; 401/403/422. |
| API-DOC-017 | POST | /api/v1/print-jobs | Create print jobs (draft for documents). | doc.print_jobs:C | PrintJobCreate → 201 PrintJobRead; 409 DUPLICATE_*, 422. |
| API-DOC-018 | GET | /api/v1/print-jobs/{id} | Get one print jobs with lines and links. | doc.print_jobs:V | → 200 PrintJobRead; 404. |
| API-DOC-019 | PATCH | /api/v1/print-jobs/{id} | Update print jobs (draft/editable fields only). | doc.print_jobs:U | PrintJobUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-DOC-020 | POST | /api/v1/print-jobs/{id}/release | Release action on print jobs. | doc.print_jobs:M | ReleaseRequest (row_version, parameters) → 200 PrintJobRead; 409 INVALID_STATE, 422. |
| API-DOC-021 | GET | /api/v1/reprints | List reprints (paged, filtered, sorted, scoped). | doc.reprints:V | Query: page, page_size, sort, filter, q → 200 Page[ReprintListItem]; 401/403/422. |
| API-DOC-022 | POST | /api/v1/reprints | Create reprints (draft for documents). | doc.reprints:C | ReprintCreate → 201 ReprintRead; 409 DUPLICATE_*, 422. |
| API-DOC-023 | GET | /api/v1/reprints/{id} | Get one reprints with lines and links. | doc.reprints:V | → 200 ReprintRead; 404. |
| API-DOC-024 | PATCH | /api/v1/reprints/{id} | Update reprints (draft/editable fields only). | doc.reprints:U | ReprintUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-DOC-025 | POST | /api/v1/reprints/{id}/approve | Approve action on reprints. | doc.reprints:M | ApproveRequest (row_version, reason) → 200 ReprintRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-DOC-01 | Document production › Templates | /templates | Distinguish new requests from renewal forms by template code. | Filterable list with detail drawer. Show tenants, form kind, locale, revision no. | Search, inspect, publish | doc.templates: API-DOC-001–005 |
| UI-DOC-02 | Document production › Certificates | /certificates | Produce a certificate only from a sealed letter and approved layout. | Filterable list with detail drawer. Show letters, templates, object key, digest. | Search, inspect, render | doc.certificates: API-DOC-006–010 |
| UI-DOC-03 | Document production › Receipts | /receipts | Distinguish an acknowledgement from a payment receipt. | Filterable list with detail drawer. Show applications, receipt no, amount, currency, receipt kind. | Search, inspect, record | doc.receipts: API-DOC-011–015 |
| UI-DOC-04 | Document production › Print Jobs | /print-jobs | Restrict printing to approved versions and record copy count. | Filterable list with detail drawer. Show templates, object key, copies. | Search, inspect, release | doc.print_jobs: API-DOC-016–020 |
| UI-DOC-05 | Document production › Reprints | /reprints | Require a reason and mark duplicate copies visibly. | Filterable list with detail drawer. Show print jobs, reason, requested by. | Search, inspect, approve | doc.reprints: API-DOC-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-081 | Publish templates | FR-081; BR-DOC-01 | A renewal selects the old-licence request layout. |
| AC-082 | Inspect templates | FR-082 | Given two templates records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-083 | Render certificates | FR-083; BR-DOC-02 | An unsealed letter produces no PDF. |
| AC-084 | Inspect certificates | FR-084 | Given two certificates records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-085 | Record receipts | FR-085; BR-DOC-03 | An acknowledgement has no monetary amount. |
| AC-086 | Inspect receipts | FR-086 | Given two receipts records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-087 | Release print jobs | FR-087 | A two-copy job records two copies against one job. |
| AC-088 | Inspect print jobs | FR-088 | Given two print jobs records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-089 | Approve reprints | FR-089 | A second print displays COPY with the original reference. |
| AC-090 | Inspect reprints | FR-090 | Given two reprints records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-081 | Publish templates | 4 | BR-DOC-01 | templates | API-DOC-005 | UI-DOC-01 | AC-081 | AT-081 ; TS-041 |
| FR-082 | Inspect templates | 4 | — | templates | API-DOC-001, API-DOC-003 | UI-DOC-01 | AC-082 | AT-082 |
| FR-083 | Render certificates | 4 | BR-DOC-02 | certificates | API-DOC-010 | UI-DOC-02 | AC-083 | AT-083 ; TS-042 |
| FR-084 | Inspect certificates | 4 | — | certificates | API-DOC-006, API-DOC-008 | UI-DOC-02 | AC-084 | AT-084 |
| FR-085 | Record receipts | 4 | BR-DOC-03 | receipts | API-DOC-015 | UI-DOC-03 | AC-085 | AT-085 ; TS-043 |
| FR-086 | Inspect receipts | 4 | — | receipts | API-DOC-011, API-DOC-013 | UI-DOC-03 | AC-086 | AT-086 |
| FR-087 | Release print jobs | 4 | — | print_jobs | API-DOC-020 | UI-DOC-04 | AC-087 | AT-087 ; TS-044 |
| FR-088 | Inspect print jobs | 4 | — | print_jobs | API-DOC-016, API-DOC-018 | UI-DOC-04 | AC-088 | AT-088 |
| FR-089 | Approve reprints | 4 | — | reprints | API-DOC-025 | UI-DOC-05 | AC-089 | AT-089 ; TS-045 |
| FR-090 | Inspect reprints | 4 | — | reprints | API-DOC-021, API-DOC-023 | UI-DOC-05 | AC-090 | AT-090 |

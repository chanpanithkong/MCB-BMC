# M12 Oversight and retention — build brief

- **Required Capabilities:** events, access reviews, holds, retention rules, disposals
- **Depends on:** IAM
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-111 | M | Verify events | The system shall correlate a letter issue with decision and actor without logging national numbers. **Acceptance:** AC-111 (Section 22). **Trace:** Rules: BR-AUD-01; Tables: events; API: API-AUD-004; UI: UI-AUD-01 |
| FR-112 | M | Inspect events | The system shall let the auditor locate events by record reference and inspect tenants, actor ref, event type, object ref, occurred at within the authorized scope. **Acceptance:** AC-112 (Section 22). **Trace:** Tables: events; API: API-AUD-001, API-AUD-003; UI: UI-AUD-01 |
| FR-113 | M | Complete access reviews | The system shall flag grants retained after a division transfer. **Acceptance:** AC-113 (Section 22). **Trace:** Rules: BR-AUD-02; Tables: access_reviews; API: API-AUD-009; UI: UI-AUD-02 |
| FR-114 | M | Inspect access reviews | The system shall let the auditor locate access reviews by record reference and inspect users, reviewer ref, outcome within the authorized scope. **Acceptance:** AC-114 (Section 22). **Trace:** Tables: access_reviews; API: API-AUD-005, API-AUD-007; UI: UI-AUD-02 |
| FR-115 | M | Place holds | The system shall prevent disposal during an active records hold. **Acceptance:** AC-115 (Section 22). **Trace:** Rules: BR-AUD-03; Tables: holds; API: API-AUD-014; UI: UI-AUD-03 |
| FR-116 | M | Inspect holds | The system shall let the auditor locate holds by record reference and inspect letters, reason, starts on within the authorized scope. **Acceptance:** AC-116 (Section 22). **Trace:** Tables: holds; API: API-AUD-010, API-AUD-012; UI: UI-AUD-03 |
| FR-117 | M | Publish retention rules | The system shall disable automatic deletion until a retention schedule is approved. **Acceptance:** AC-117 (Section 22). **Trace:** Tables: retention_rules; API: API-AUD-019; UI: UI-AUD-04 |
| FR-118 | M | Inspect retention rules | The system shall let the auditor locate retention rules by record reference and inspect tenants, record kind, duration days within the authorized scope. **Acceptance:** AC-118 (Section 22). **Trace:** Tables: retention_rules; API: API-AUD-015, API-AUD-017; UI: UI-AUD-04 |
| FR-119 | M | Confirm disposals | The system shall recheck active holds immediately before removal. **Acceptance:** AC-119 (Section 22). **Trace:** Tables: disposals; API: API-AUD-023; UI: UI-AUD-05 |
| FR-120 | M | Inspect disposals | The system shall let the auditor locate disposals by record reference and inspect retention rules, object ref, authorized by within the authorized scope. **Acceptance:** AC-120 (Section 22). **Trace:** Tables: disposals; API: API-AUD-020, API-AUD-022; UI: UI-AUD-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-AUD-01 | Events | Correlate a letter issue with decision and actor without logging national numbers. | Auditor records any exception. One successful issue yields one issue event. |
| BR-AUD-02 | Access Reviews | Flag grants retained after a division transfer. | Auditor records any exception. Two old district grants appear as two exceptions. |
| BR-AUD-03 | Holds | Prevent disposal during an active records hold. | Auditor records any exception. One held certificate survives a scheduled purge. |

## Database tables

### `events`
_Events used to correlate a letter issue with decision and actor without logging national numbers. Module: M12 Oversight and retention. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| request_ref | UUID | — | N | — | Correlation key for a single service transaction. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for events. Enforce the same authority on both sides. |
| actor_ref | TEXT | — | N | — | Actor ref for events. Preserve source formatting. |
| event_type | TEXT | — | N | — | Event type for events. Preserve source formatting. |
| object_ref | TEXT | — | N | — | Object ref for events. Preserve source formatting. |
| occurred_at | TIMESTAMPTZ | — | N | — | Occurred at for events. Validate before commit. |

### `access_reviews`
_Access reviews used to flag grants retained after a division transfer. Module: M12 Oversight and retention. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| user_id | UUID | FK→users | N | — | User id for access reviews. Enforce the same authority on both sides. |
| reviewer_ref | TEXT | — | N | — | Reviewer ref for access reviews. Preserve source formatting. |
| outcome | TEXT | — | N | — | Outcome for access reviews. Preserve source formatting. |

### `holds`
_Holds used to prevent disposal during an active records hold. Module: M12 Oversight and retention. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for holds. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for holds. Preserve source formatting. |
| starts_on | DATE | — | N | — | Starts on for holds. Validate before commit. |

### `retention_rules`
_Retention rules used to disable automatic deletion until a retention schedule is approved. Module: M12 Oversight and retention. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for retention rules. Enforce the same authority on both sides. |
| record_kind | TEXT | — | N | — | Record kind for retention rules. Preserve source formatting. |
| duration_days | INTEGER | — | Y | — | Duration days for retention rules. Validate before commit. |

### `disposals`
_Disposals used to recheck active holds immediately before removal. Module: M12 Oversight and retention. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| retention_rule_id | UUID | FK→retention_rules | N | — | Retention rule id for disposals. Enforce the same authority on both sides. |
| object_ref | TEXT | — | N | — | Object ref for disposals. Preserve source formatting. |
| authorized_by | TEXT | — | N | — | Authorized by for disposals. Preserve source formatting. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-AUD-001 | GET | /api/v1/events | List events (paged, filtered, sorted, scoped). | aud.events:V | Query: page, page_size, sort, filter, q → 200 Page[EventListItem]; 401/403/422. |
| API-AUD-002 | POST | /api/v1/events | Create events (draft for documents). | aud.events:C | EventCreate → 201 EventRead; 409 DUPLICATE_*, 422. |
| API-AUD-003 | GET | /api/v1/events/{id} | Get one events with lines and links. | aud.events:V | → 200 EventRead; 404. |
| API-AUD-004 | POST | /api/v1/events/{id}/verify | Verify action on events. | aud.events:M | VerifyRequest (row_version, parameters) → 200 EventRead; 409 INVALID_STATE, 422. |
| API-AUD-005 | GET | /api/v1/access-reviews | List access reviews (paged, filtered, sorted, scoped). | aud.access_reviews:V | Query: page, page_size, sort, filter, q → 200 Page[AccessReviewListItem]; 401/403/422. |
| API-AUD-006 | POST | /api/v1/access-reviews | Create access reviews (draft for documents). | aud.access_reviews:C | AccessReviewCreate → 201 AccessReviewRead; 409 DUPLICATE_*, 422. |
| API-AUD-007 | GET | /api/v1/access-reviews/{id} | Get one access reviews with lines and links. | aud.access_reviews:V | → 200 AccessReviewRead; 404. |
| API-AUD-008 | PATCH | /api/v1/access-reviews/{id} | Update access reviews (draft/editable fields only). | aud.access_reviews:U | AccessReviewUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-AUD-009 | POST | /api/v1/access-reviews/{id}/complete | Complete action on access reviews. | aud.access_reviews:M | CompleteRequest (row_version, parameters) → 200 AccessReviewRead; 409 INVALID_STATE, 422. |
| API-AUD-010 | GET | /api/v1/holds | List holds (paged, filtered, sorted, scoped). | aud.holds:V | Query: page, page_size, sort, filter, q → 200 Page[HoldListItem]; 401/403/422. |
| API-AUD-011 | POST | /api/v1/holds | Create holds (draft for documents). | aud.holds:C | HoldCreate → 201 HoldRead; 409 DUPLICATE_*, 422. |
| API-AUD-012 | GET | /api/v1/holds/{id} | Get one holds with lines and links. | aud.holds:V | → 200 HoldRead; 404. |
| API-AUD-013 | PATCH | /api/v1/holds/{id} | Update holds (draft/editable fields only). | aud.holds:U | HoldUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-AUD-014 | POST | /api/v1/holds/{id}/place | Place action on holds. | aud.holds:M | PlaceRequest (row_version, parameters) → 200 HoldRead; 409 INVALID_STATE, 422. |
| API-AUD-015 | GET | /api/v1/retention-rules | List retention rules (paged, filtered, sorted, scoped). | aud.retention_rules:V | Query: page, page_size, sort, filter, q → 200 Page[RetentionRuleListItem]; 401/403/422. |
| API-AUD-016 | POST | /api/v1/retention-rules | Create retention rules (draft for documents). | aud.retention_rules:C | RetentionRuleCreate → 201 RetentionRuleRead; 409 DUPLICATE_*, 422. |
| API-AUD-017 | GET | /api/v1/retention-rules/{id} | Get one retention rules with lines and links. | aud.retention_rules:V | → 200 RetentionRuleRead; 404. |
| API-AUD-018 | PATCH | /api/v1/retention-rules/{id} | Update retention rules (draft/editable fields only). | aud.retention_rules:U | RetentionRuleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-AUD-019 | POST | /api/v1/retention-rules/{id}/publish | Publish action on retention rules. | aud.retention_rules:M | PublishRequest (row_version, parameters) → 200 RetentionRuleRead; 409 INVALID_STATE, 422. |
| API-AUD-020 | GET | /api/v1/disposals | List disposals (paged, filtered, sorted, scoped). | aud.disposals:V | Query: page, page_size, sort, filter, q → 200 Page[DisposalListItem]; 401/403/422. |
| API-AUD-021 | POST | /api/v1/disposals | Create disposals (draft for documents). | aud.disposals:C | DisposalCreate → 201 DisposalRead; 409 DUPLICATE_*, 422. |
| API-AUD-022 | GET | /api/v1/disposals/{id} | Get one disposals with lines and links. | aud.disposals:V | → 200 DisposalRead; 404. |
| API-AUD-023 | POST | /api/v1/disposals/{id}/confirm | Confirm action on disposals. | aud.disposals:M | ConfirmRequest (row_version, parameters) → 200 DisposalRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-AUD-01 | Oversight and retention › Events | /events | Correlate a letter issue with decision and actor without logging national numbers. | Filterable list with detail drawer. Show tenants, actor ref, event type, object ref, occurred at. | Search, inspect, verify | aud.events: API-AUD-001–004 |
| UI-AUD-02 | Oversight and retention › Access Reviews | /access-reviews | Flag grants retained after a division transfer. | Filterable list with detail drawer. Show users, reviewer ref, outcome. | Search, inspect, complete | aud.access_reviews: API-AUD-005–009 |
| UI-AUD-03 | Oversight and retention › Holds | /holds | Prevent disposal during an active records hold. | Filterable list with detail drawer. Show letters, reason, starts on. | Search, inspect, place | aud.holds: API-AUD-010–014 |
| UI-AUD-04 | Oversight and retention › Retention Rules | /retention-rules | Disable automatic deletion until a retention schedule is approved. | Filterable list with detail drawer. Show tenants, record kind, duration days. | Search, inspect, publish | aud.retention_rules: API-AUD-015–019 |
| UI-AUD-05 | Oversight and retention › Disposals | /disposals | Recheck active holds immediately before removal. | Filterable list with detail drawer. Show retention rules, object ref, authorized by. | Search, inspect, confirm | aud.disposals: API-AUD-020–023 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-111 | Verify events | FR-111; BR-AUD-01 | One successful issue yields one issue event. |
| AC-112 | Inspect events | FR-112 | Given two events records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-113 | Complete access reviews | FR-113; BR-AUD-02 | Two old district grants appear as two exceptions. |
| AC-114 | Inspect access reviews | FR-114 | Given two access reviews records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-115 | Place holds | FR-115; BR-AUD-03 | One held certificate survives a scheduled purge. |
| AC-116 | Inspect holds | FR-116 | Given two holds records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-117 | Publish retention rules | FR-117 | A missing duration schedules zero deletions. |
| AC-118 | Inspect retention rules | FR-118 | Given two retention rules records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-119 | Confirm disposals | FR-119 | A hold arriving after scheduling cancels the removal. |
| AC-120 | Inspect disposals | FR-120 | Given two disposals records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-111 | Verify events | 1 | BR-AUD-01 | events | API-AUD-004 | UI-AUD-01 | AC-111 | AT-111 ; TS-056 |
| FR-112 | Inspect events | 1 | — | events | API-AUD-001, API-AUD-003 | UI-AUD-01 | AC-112 | AT-112 |
| FR-113 | Complete access reviews | 1 | BR-AUD-02 | access_reviews | API-AUD-009 | UI-AUD-02 | AC-113 | AT-113 ; TS-057 |
| FR-114 | Inspect access reviews | 1 | — | access_reviews | API-AUD-005, API-AUD-007 | UI-AUD-02 | AC-114 | AT-114 |
| FR-115 | Place holds | 1 | BR-AUD-03 | holds | API-AUD-014 | UI-AUD-03 | AC-115 | AT-115 ; TS-058 |
| FR-116 | Inspect holds | 1 | — | holds | API-AUD-010, API-AUD-012 | UI-AUD-03 | AC-116 | AT-116 |
| FR-117 | Publish retention rules | 1 | — | retention_rules | API-AUD-019 | UI-AUD-04 | AC-117 | AT-117 ; TS-059 |
| FR-118 | Inspect retention rules | 1 | — | retention_rules | API-AUD-015, API-AUD-017 | UI-AUD-04 | AC-118 | AT-118 |
| FR-119 | Confirm disposals | 1 | — | disposals | API-AUD-023 | UI-AUD-05 | AC-119 | AT-119 ; TS-060 |
| FR-120 | Inspect disposals | 1 | — | disposals | API-AUD-020, API-AUD-022 | UI-AUD-05 | AC-120 | AT-120 |

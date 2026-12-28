# M16 Enterprise operations — build brief

- **Required Capabilities:** identity providers provisioning events service sites recovery runs incident records
- **Depends on:** JUR, IAM
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-151 | M | Identity providers | The system shall map a verified enterprise identity to an authority by provider and stable subject. **Acceptance:** AC-151 (Section 22). **Trace:** Rules: BR-OPS-01; Tables: identity_providers; API: API-OPS-005, API-OPS-003; UI: UI-OPS-01 |
| FR-152 | M | Identity providers · Scope | The system shall require the authority MFA assurance level for approval and export. **Acceptance:** AC-152 (Section 22). **Trace:** Rules: BR-OPS-01; Tables: identity_providers; API: API-OPS-005, API-OPS-003; UI: UI-OPS-01 |
| FR-153 | M | Provisioning events | The system shall disable departed staff and terminate all sessions within the agreed revocation interval. **Acceptance:** AC-153 (Section 22). **Trace:** Rules: BR-OPS-02; Tables: provisioning_events; API: API-OPS-009, API-OPS-008; UI: UI-OPS-02 |
| FR-154 | M | Provisioning events · Continuity | The system shall process membership changes in source sequence and suppress replay. **Acceptance:** AC-154 (Section 22). **Trace:** Rules: BR-OPS-02; Tables: provisioning_events; API: API-OPS-009, API-OPS-008; UI: UI-OPS-02 |
| FR-155 | M | Service sites | The system shall confirm residency eligibility and fence the previous writer before enabling a standby. **Acceptance:** AC-155 (Section 22). **Trace:** Tables: service_sites; API: API-OPS-014, API-OPS-012; UI: UI-OPS-03 |
| FR-156 | M | Service sites · Policy check | The system shall pause new issuance when exclusive ownership cannot be proven. **Acceptance:** AC-156 (Section 22). **Trace:** Tables: service_sites; API: API-OPS-014, API-OPS-012; UI: UI-OPS-03 |
| FR-157 | M | Recovery runs | The system shall compare restored decisions, sealed payloads and series high-water values before reopening. **Acceptance:** AC-157 (Section 22). **Trace:** Tables: recovery_runs; API: API-OPS-018, API-OPS-017; UI: UI-OPS-04 |
| FR-158 | M | Recovery runs · Validation | The system shall replay pending print jobs using the original request identity. **Acceptance:** AC-158 (Section 22). **Trace:** Tables: recovery_runs; API: API-OPS-018, API-OPS-017; UI: UI-OPS-04 |
| FR-159 | M | Incident records | The system shall route service or privacy incidents to named responders under the authority response plan. **Acceptance:** AC-159 (Section 22). **Trace:** Tables: incident_records; API: API-OPS-023, API-OPS-021; UI: UI-OPS-05 |
| FR-160 | M | Incident records · Audit | The system shall retain an evidence timeline and route notification decisions for local review. **Acceptance:** AC-160 (Section 22). **Trace:** Tables: incident_records; API: API-OPS-023, API-OPS-021; UI: UI-OPS-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-OPS-01 | Identity providers | Map a verified enterprise identity to an authority by provider and stable subject. | The second identity receives no role and no linked session. Escalate exceptions to the operations lead. |
| BR-OPS-02 | Provisioning events | Disable departed staff and terminate all sessions within the agreed revocation interval. | Within 60 seconds neither session nor the grant permits access. Escalate exceptions to the operations lead. |

## Database tables

### `identity_providers`
_Identity providers. Used to map a verified enterprise identity to an authority by provider and stable subject. Module: M16 Enterprise operations. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for identity providers. Reject foreign tenant references. |
| issuer | TEXT | — | N | — | Issuer for identity providers. Validate against the active profile. |
| client_ref | TEXT | — | N | — | Client ref for identity providers. Validate against the active profile. |
| allowed_groups | JSONB | — | N | — | Allowed groups for identity providers. Validate against the active profile. |
| enabled_at | TIMESTAMPTZ | IDX | Y | — | Enabled at for identity providers. Store UTC instant. |

### `provisioning_events`
_Provisioning events. Used to disable departed staff and terminate all sessions within the agreed revocation interval. Module: M16 Enterprise operations. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| subject_ref | TEXT | — | N | — | Stable identity within the configured issuer. |
| change_kind | TEXT | — | N | — | Grant, suspend or restore. |
| identity_provider_id | UUID | FK→identity_providers | N | — | Identity provider id for provisioning events. Reject foreign tenant references. |
| user_id | UUID | FK→users | N | — | User id for provisioning events. Reject foreign tenant references. |
| external_ref | TEXT | — | N | — | External ref for provisioning events. Validate against the active profile. |
| event_seq | INTEGER | — | N | — | Event seq for provisioning events. Validate against the active profile. |
| received_at | TIMESTAMPTZ | IDX | N | — | Received at for provisioning events. Store UTC instant. |

### `service_sites`
_Service sites. Used to confirm residency eligibility and fence the previous writer before enabling a standby. Module: M16 Enterprise operations. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| writer_lease_until | TIMESTAMPTZ | — | Y | — | Exclusive write authorization expiry. |
| residency_rule_id | UUID | FK→residency_rules | N | — | Residency rule id for service sites. Reject foreign tenant references. |
| region_code | TEXT | IDX | N | — | Region code for service sites. Validate against the active profile. |
| site_role | TEXT | — | N | — | Site role for service sites. Validate against the active profile. |
| health_at | TIMESTAMPTZ | IDX | N | — | Health at for service sites. Store UTC instant. |
| fence_epoch | INTEGER | — | N | — | Fence epoch for service sites. Validate against the active profile. |

### `recovery_runs`
_Recovery runs. Used to compare restored decisions, sealed payloads and series high-water values before reopening. Module: M16 Enterprise operations. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| service_site_id | UUID | FK→service_sites | N | — | Service site id for recovery runs. Reject foreign tenant references. |
| started_at | TIMESTAMPTZ | IDX | N | — | Started at for recovery runs. Store UTC instant. |
| restored_at | TIMESTAMPTZ | IDX | Y | — | Restored at for recovery runs. Store UTC instant. |
| checkpoint_ref | TEXT | — | N | — | Checkpoint ref for recovery runs. Validate against the active profile. |
| evidence_ref | TEXT | — | N | — | Evidence ref for recovery runs. Validate against the active profile. |

### `incident_records`
_Incident records. Used to route service or privacy incidents to named responders under the authority response plan. Module: M16 Enterprise operations. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| response_log | JSONB | — | N | — | Timestamped events, owners and evidence pointers. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for incident records. Reject foreign tenant references. |
| severity | TEXT | — | N | — | Severity for incident records. Validate against the active profile. |
| detected_at | TIMESTAMPTZ | IDX | N | — | Detected at for incident records. Store UTC instant. |
| owner_ref | TEXT | — | N | — | Owner ref for incident records. Validate against the active profile. |
| review_due_at | TIMESTAMPTZ | IDX | N | — | Review due at for incident records. Store UTC instant. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-OPS-001 | GET | /api/v1/identity-providers | List identity providers (paged, filtered, sorted, scoped). | ops.identity_providers:V | Query: page, page_size, sort, filter, q → 200 Page[IdentityProviderListItem]; 401/403/422. |
| API-OPS-002 | POST | /api/v1/identity-providers | Create identity providers (draft for documents). | ops.identity_providers:C | IdentityProviderCreate → 201 IdentityProviderRead; 409 DUPLICATE_*, 422. |
| API-OPS-003 | GET | /api/v1/identity-providers/{id} | Get one identity providers with lines and links. | ops.identity_providers:V | → 200 IdentityProviderRead; 404. |
| API-OPS-004 | PATCH | /api/v1/identity-providers/{id} | Update identity providers (draft/editable fields only). | ops.identity_providers:U | IdentityProviderUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-OPS-005 | POST | /api/v1/identity-providers/{id}/connect | Connect action on identity providers. | ops.identity_providers:M | ConnectRequest (row_version, parameters) → 200 IdentityProviderRead; 409 INVALID_STATE, 422. |
| API-OPS-006 | GET | /api/v1/provisioning-events | List provisioning events (paged, filtered, sorted, scoped). | ops.provisioning_events:V | Query: page, page_size, sort, filter, q → 200 Page[ProvisioningEventListItem]; 401/403/422. |
| API-OPS-007 | POST | /api/v1/provisioning-events | Create provisioning events (draft for documents). | ops.provisioning_events:C | ProvisioningEventCreate → 201 ProvisioningEventRead; 409 DUPLICATE_*, 422. |
| API-OPS-008 | GET | /api/v1/provisioning-events/{id} | Get one provisioning events with lines and links. | ops.provisioning_events:V | → 200 ProvisioningEventRead; 404. |
| API-OPS-009 | POST | /api/v1/provisioning-events/{id}/apply | Apply action on provisioning events. | ops.provisioning_events:M | ApplyRequest (row_version, parameters) → 200 ProvisioningEventRead; 409 INVALID_STATE, 422. |
| API-OPS-010 | GET | /api/v1/service-sites | List service sites (paged, filtered, sorted, scoped). | ops.service_sites:V | Query: page, page_size, sort, filter, q → 200 Page[ServiceSiteListItem]; 401/403/422. |
| API-OPS-011 | POST | /api/v1/service-sites | Create service sites (draft for documents). | ops.service_sites:C | ServiceSiteCreate → 201 ServiceSiteRead; 409 DUPLICATE_*, 422. |
| API-OPS-012 | GET | /api/v1/service-sites/{id} | Get one service sites with lines and links. | ops.service_sites:V | → 200 ServiceSiteRead; 404. |
| API-OPS-013 | PATCH | /api/v1/service-sites/{id} | Update service sites (draft/editable fields only). | ops.service_sites:U | ServiceSiteUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-OPS-014 | POST | /api/v1/service-sites/{id}/promote-site | Promote site action on service sites. | ops.service_sites:A | PromoteSiteRequest (row_version, parameters) → 200 ServiceSiteRead; 409 INVALID_STATE, 422. |
| API-OPS-015 | GET | /api/v1/recovery-runs | List recovery runs (paged, filtered, sorted, scoped). | ops.recovery_runs:V | Query: page, page_size, sort, filter, q → 200 Page[RecoveryRunListItem]; 401/403/422. |
| API-OPS-016 | POST | /api/v1/recovery-runs | Create recovery runs (draft for documents). | ops.recovery_runs:C | RecoveryRunCreate → 201 RecoveryRunRead; 409 DUPLICATE_*, 422. |
| API-OPS-017 | GET | /api/v1/recovery-runs/{id} | Get one recovery runs with lines and links. | ops.recovery_runs:V | → 200 RecoveryRunRead; 404. |
| API-OPS-018 | POST | /api/v1/recovery-runs/{id}/reconcile | Reconcile action on recovery runs. | ops.recovery_runs:M | ReconcileRequest (row_version, parameters) → 200 RecoveryRunRead; 409 INVALID_STATE, 422. |
| API-OPS-019 | GET | /api/v1/incident-records | List incident records (paged, filtered, sorted, scoped). | ops.incident_records:V | Query: page, page_size, sort, filter, q → 200 Page[IncidentRecordListItem]; 401/403/422. |
| API-OPS-020 | POST | /api/v1/incident-records | Create incident records (draft for documents). | ops.incident_records:C | IncidentRecordCreate → 201 IncidentRecordRead; 409 DUPLICATE_*, 422. |
| API-OPS-021 | GET | /api/v1/incident-records/{id} | Get one incident records with lines and links. | ops.incident_records:V | → 200 IncidentRecordRead; 404. |
| API-OPS-022 | PATCH | /api/v1/incident-records/{id} | Update incident records (draft/editable fields only). | ops.incident_records:U | IncidentRecordUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-OPS-023 | POST | /api/v1/incident-records/{id}/escalate | Escalate action on incident records. | ops.incident_records:M | EscalateRequest (row_version, parameters) → 200 IncidentRecordRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-OPS-01 | Enterprise operations › Identity providers | /identity-providers | Map a verified enterprise identity to an authority by provider and stable subject. | Scope and revision header. Show tenants, issuer, client ref, allowed groups, enabled at. | Sign in through the second provider with no approved membership. Show the recorded outcome. | ops.identity_providers: API-OPS-001–005 |
| UI-OPS-02 | Enterprise operations › Provisioning events | /provisioning-events | Disable departed staff and terminate all sessions within the agreed revocation interval. | Scope and revision header. Show identity providers, users, external ref, event seq, received at. | Apply a suspension event and poll both sessions and the export grant. Show the recorded outcome. | ops.provisioning_events: API-OPS-006–009 |
| UI-OPS-03 | Enterprise operations › Service sites | /service-sites | Confirm residency eligibility and fence the previous writer before enabling a standby. | Scope and revision header. Show residency rules, region code, site role, health at, fence epoch. | Try to promote both during a simulated partition. Show the recorded outcome. | ops.service_sites: API-OPS-010–014 |
| UI-OPS-04 | Enterprise operations › Recovery runs | /recovery-runs | Compare restored decisions, sealed payloads and series high-water values before reopening. | Scope and revision header. Show service sites, started at, restored at, checkpoint ref, evidence ref. | Run the reconciliation gate before enabling writes. Show the recorded outcome. | ops.recovery_runs: API-OPS-015–018 |
| UI-OPS-05 | Enterprise operations › Incident records | /incident-records | Route service or privacy incidents to named responders under the authority response plan. | Scope and revision header. Show tenants, severity, detected at, owner ref, review due at. | Open the incident and inspect the responder timeline. Show the recorded outcome. | ops.incident_records: API-OPS-019–023 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-151 | Identity providers | FR-151; BR-OPS-01 | The second identity receives no role and no linked session. |
| AC-152 | Identity providers · Scope | FR-152; BR-OPS-01 | An ordinary SSO session cannot authorize a decision until step-up succeeds. |
| AC-153 | Provisioning events | FR-153; BR-OPS-02 | Within 60 seconds neither session nor the grant permits access. |
| AC-154 | Provisioning events · Continuity | FR-154; BR-OPS-02 | After suspension event 42, replay of grant event 41 restores zero permissions. |
| AC-155 | Service sites | FR-155 | At most one writer accepts an issue transaction. |
| AC-156 | Service sites · Policy check | FR-156 | An uncertain writer returns 503 and consumes no number. |
| AC-157 | Recovery runs | FR-157 | The authority stays read-only until the missing issuance is reconciled. |
| AC-158 | Recovery runs · Validation | FR-158 | Replaying the same committed job twice produces one downloadable original. |
| AC-159 | Incident records | FR-159 | The assigned team receives an alert within five minutes without applicant data. |
| AC-160 | Incident records · Audit | FR-160 | Closure requires a reviewer, rationale, containment time and evidence reference. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-151 | Identity providers | 1 | BR-OPS-01 | identity_providers | API-OPS-005, API-OPS-003 | UI-OPS-01 | AC-151 | AT-151 ; TS-076 |
| FR-152 | Identity providers · Scope | 1 | BR-OPS-01 | identity_providers | API-OPS-005, API-OPS-003 | UI-OPS-01 | AC-152 | AT-152 ; TS-076 |
| FR-153 | Provisioning events | 1 | BR-OPS-02 | provisioning_events | API-OPS-009, API-OPS-008 | UI-OPS-02 | AC-153 | AT-153 ; TS-077 |
| FR-154 | Provisioning events · Continuity | 1 | BR-OPS-02 | provisioning_events | API-OPS-009, API-OPS-008 | UI-OPS-02 | AC-154 | AT-154 ; TS-077 |
| FR-155 | Service sites | 1 | — | service_sites | API-OPS-014, API-OPS-012 | UI-OPS-03 | AC-155 | AT-155 ; TS-078 |
| FR-156 | Service sites · Policy check | 1 | — | service_sites | API-OPS-014, API-OPS-012 | UI-OPS-03 | AC-156 | AT-156 ; TS-078 |
| FR-157 | Recovery runs | 1 | — | recovery_runs | API-OPS-018, API-OPS-017 | UI-OPS-04 | AC-157 | AT-157 ; TS-079 |
| FR-158 | Recovery runs · Validation | 1 | — | recovery_runs | API-OPS-018, API-OPS-017 | UI-OPS-04 | AC-158 | AT-158 ; TS-079 |
| FR-159 | Incident records | 1 | — | incident_records | API-OPS-023, API-OPS-021 | UI-OPS-05 | AC-159 | AT-159 ; TS-080 |
| FR-160 | Incident records · Audit | 1 | — | incident_records | API-OPS-023, API-OPS-021 | UI-OPS-05 | AC-160 | AT-160 ; TS-080 |

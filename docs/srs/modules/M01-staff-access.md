# M01 Staff access — build brief

- **Required Capabilities:** tenants, users, roles, grants, sessions
- **Depends on:** None
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-001 | M | Register tenants | The system shall reserve an authority code across deployments within the same installation. **Acceptance:** AC-001 (Section 22). **Trace:** Rules: BR-IAM-01; Tables: tenants; API: API-IAM-005; UI: UI-IAM-01 |
| FR-002 | M | Inspect tenants | The system shall let the administrator locate tenants by record reference and inspect office code, office name within the authorized scope. **Acceptance:** AC-002 (Section 22). **Trace:** Tables: tenants; API: API-IAM-001, API-IAM-003; UI: UI-IAM-01 |
| FR-003 | M | Activate users | The system shall require verified enrolment before enabling a migrated account. **Acceptance:** AC-003 (Section 22). **Trace:** Rules: BR-IAM-02; Tables: users; API: API-IAM-010; UI: UI-IAM-02 |
| FR-004 | M | Inspect users | The system shall let the administrator locate users by record reference and inspect tenants, login name, division, position, phone within the authorized scope. **Acceptance:** AC-004 (Section 22). **Trace:** Tables: users; API: API-IAM-006, API-IAM-008; UI: UI-IAM-02 |
| FR-005 | M | Assign roles | The system shall prevent combining intake and final authorization on one account. **Acceptance:** AC-005 (Section 22). **Trace:** Rules: BR-IAM-03; Tables: roles; API: API-IAM-015; UI: UI-IAM-03 |
| FR-006 | M | Inspect roles | The system shall let the administrator locate roles by record reference and inspect tenants, role code, title within the authorized scope. **Acceptance:** AC-006 (Section 22). **Trace:** Tables: roles; API: API-IAM-011, API-IAM-013; UI: UI-IAM-03 |
| FR-007 | M | Expire grants | The system shall withdraw a district grant at the configured local boundary. **Acceptance:** AC-007 (Section 22). **Trace:** Tables: grants; API: API-IAM-020; UI: UI-IAM-04 |
| FR-008 | M | Inspect grants | The system shall let the administrator locate grants by record reference and inspect users, roles, district code, expires on within the authorized scope. **Acceptance:** AC-008 (Section 22). **Trace:** Tables: grants; API: API-IAM-016, API-IAM-018; UI: UI-IAM-04 |
| FR-009 | M | Revoke sessions | The system shall invalidate refresh access on staff suspension. **Acceptance:** AC-009 (Section 22). **Trace:** Tables: sessions; API: API-IAM-025; UI: UI-IAM-05 |
| FR-010 | M | Inspect sessions | The system shall let the administrator locate sessions by record reference and inspect users, valid until, device ref within the authorized scope. **Acceptance:** AC-010 (Section 22). **Trace:** Tables: sessions; API: API-IAM-021, API-IAM-023; UI: UI-IAM-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-IAM-01 | Tenants | Reserve an authority code across deployments within the same installation. | Administrator records any exception. A second BMC fails with 409. |
| BR-IAM-02 | Users | Require verified enrolment before enabling a migrated account. | Administrator records any exception. Five imported profiles produce zero enabled logins. |
| BR-IAM-03 | Roles | Prevent combining intake and final authorization on one account. | Administrator records any exception. Adding approver to an intake clerk fails. |

## Database tables

### `tenants`
_Tenants used to reserve an authority code across deployments within the same installation. Module: M01 Staff access. Kind: global._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "global": id UUID PK, created_at, row_version. |
| office_code | TEXT | IDX | N | — | Office code for tenants. Preserve source formatting. |
| office_name | TEXT | — | N | — | Office name for tenants. Preserve source formatting. |

### `users`
_Users used to require verified enrolment before enabling a migrated account. Module: M01 Staff access. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for users. Enforce the same authority on both sides. |
| login_name | TEXT | — | N | — | Login name for users. Preserve source formatting. |
| division | TEXT | — | N | — | Division for users. Preserve source formatting. |
| position | TEXT | — | N | — | Position for users. Preserve source formatting. |
| phone | TEXT | — | Y | — | Phone for users. Preserve source formatting. |

### `roles`
_Roles used to prevent combining intake and final authorization on one account. Module: M01 Staff access. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for roles. Enforce the same authority on both sides. |
| role_code | TEXT | IDX | N | — | Role code for roles. Preserve source formatting. |
| title | TEXT | — | N | — | Title for roles. Preserve source formatting. |

### `grants`
_Grants used to withdraw a district grant at the configured local boundary. Module: M01 Staff access. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| user_id | UUID | FK→users | N | — | User id for grants. Enforce the same authority on both sides. |
| role_id | UUID | FK→roles | N | — | Role id for grants. Enforce the same authority on both sides. |
| district_code | TEXT | IDX | Y | — | District code for grants. Preserve source formatting. |
| expires_on | DATE | — | N | — | Expires on for grants. Validate before commit. |

### `sessions`
_Sessions used to invalidate refresh access on staff suspension. Module: M01 Staff access. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| user_id | UUID | FK→users | N | — | User id for sessions. Enforce the same authority on both sides. |
| valid_until | TIMESTAMPTZ | — | N | — | Valid until for sessions. Validate before commit. |
| device_ref | TEXT | — | N | — | Device ref for sessions. Preserve source formatting. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-IAM-001 | GET | /api/v1/tenants | List tenants (paged, filtered, sorted, scoped). | iam.tenants:V | Query: page, page_size, sort, filter, q → 200 Page[TenantListItem]; 401/403/422. |
| API-IAM-002 | POST | /api/v1/tenants | Create tenants (draft for documents). | iam.tenants:C | TenantCreate → 201 TenantRead; 409 DUPLICATE_*, 422. |
| API-IAM-003 | GET | /api/v1/tenants/{id} | Get one tenants with lines and links. | iam.tenants:V | → 200 TenantRead; 404. |
| API-IAM-004 | PATCH | /api/v1/tenants/{id} | Update tenants (draft/editable fields only). | iam.tenants:U | TenantUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-IAM-005 | POST | /api/v1/tenants/{id}/register | Register action on tenants. | iam.tenants:M | RegisterRequest (row_version, parameters) → 200 TenantRead; 409 INVALID_STATE, 422. |
| API-IAM-006 | GET | /api/v1/users | List users (paged, filtered, sorted, scoped). | iam.users:V | Query: page, page_size, sort, filter, q → 200 Page[UserListItem]; 401/403/422. |
| API-IAM-007 | POST | /api/v1/users | Create users (draft for documents). | iam.users:C | UserCreate → 201 UserRead; 409 DUPLICATE_*, 422. |
| API-IAM-008 | GET | /api/v1/users/{id} | Get one users with lines and links. | iam.users:V | → 200 UserRead; 404. |
| API-IAM-009 | PATCH | /api/v1/users/{id} | Update users (draft/editable fields only). | iam.users:U | UserUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-IAM-010 | POST | /api/v1/users/{id}/activate | Activate action on users. | iam.users:M | ActivateRequest (row_version, parameters) → 200 UserRead; 409 INVALID_STATE, 422. |
| API-IAM-011 | GET | /api/v1/roles | List roles (paged, filtered, sorted, scoped). | iam.roles:V | Query: page, page_size, sort, filter, q → 200 Page[RoleListItem]; 401/403/422. |
| API-IAM-012 | POST | /api/v1/roles | Create roles (draft for documents). | iam.roles:C | RoleCreate → 201 RoleRead; 409 DUPLICATE_*, 422. |
| API-IAM-013 | GET | /api/v1/roles/{id} | Get one roles with lines and links. | iam.roles:V | → 200 RoleRead; 404. |
| API-IAM-014 | PATCH | /api/v1/roles/{id} | Update roles (draft/editable fields only). | iam.roles:U | RoleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-IAM-015 | POST | /api/v1/roles/{id}/assign | Assign action on roles. | iam.roles:M | AssignRequest (row_version, parameters) → 200 RoleRead; 409 INVALID_STATE, 422. |
| API-IAM-016 | GET | /api/v1/grants | List grants (paged, filtered, sorted, scoped). | iam.grants:V | Query: page, page_size, sort, filter, q → 200 Page[GrantListItem]; 401/403/422. |
| API-IAM-017 | POST | /api/v1/grants | Create grants (draft for documents). | iam.grants:C | GrantCreate → 201 GrantRead; 409 DUPLICATE_*, 422. |
| API-IAM-018 | GET | /api/v1/grants/{id} | Get one grants with lines and links. | iam.grants:V | → 200 GrantRead; 404. |
| API-IAM-019 | PATCH | /api/v1/grants/{id} | Update grants (draft/editable fields only). | iam.grants:U | GrantUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-IAM-020 | POST | /api/v1/grants/{id}/expire | Expire action on grants. | iam.grants:M | ExpireRequest (row_version, parameters) → 200 GrantRead; 409 INVALID_STATE, 422. |
| API-IAM-021 | GET | /api/v1/sessions | List sessions (paged, filtered, sorted, scoped). | iam.sessions:V | Query: page, page_size, sort, filter, q → 200 Page[SessionListItem]; 401/403/422. |
| API-IAM-022 | POST | /api/v1/sessions | Create sessions (draft for documents). | iam.sessions:C | SessionCreate → 201 SessionRead; 409 DUPLICATE_*, 422. |
| API-IAM-023 | GET | /api/v1/sessions/{id} | Get one sessions with lines and links. | iam.sessions:V | → 200 SessionRead; 404. |
| API-IAM-024 | PATCH | /api/v1/sessions/{id} | Update sessions (draft/editable fields only). | iam.sessions:U | SessionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-IAM-025 | POST | /api/v1/sessions/{id}/revoke | Revoke action on sessions. | iam.sessions:M | RevokeRequest (row_version, reason) → 200 SessionRead; 409 INVALID_STATE, 422. |
| API-IAM-026 | POST | /api/v1/sessions/login | Login action on sessions. | Public (MFA) | LoginRequest (row_version, parameters) → 200 SessionRead; 409 INVALID_STATE, 422. |
| API-IAM-027 | POST | /api/v1/sessions/refresh | Refresh action on sessions. | Public (Rotating token) | RefreshRequest (row_version, parameters) → 200 SessionRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-IAM-01 | Staff access › Tenants | /tenants | Reserve an authority code across deployments within the same installation. | Filterable list with detail drawer. Show office code, office name. | Search, inspect, register | iam.tenants: API-IAM-001–005 |
| UI-IAM-02 | Staff access › Users | /users | Require verified enrolment before enabling a migrated account. | Filterable list with detail drawer. Show tenants, login name, division, position, phone. | Search, inspect, activate | iam.users: API-IAM-006–010 |
| UI-IAM-03 | Staff access › Roles | /roles | Prevent combining intake and final authorization on one account. | Filterable list with detail drawer. Show tenants, role code, title. | Search, inspect, assign | iam.roles: API-IAM-011–015 |
| UI-IAM-04 | Staff access › Grants | /grants | Withdraw a district grant at the configured local boundary. | Filterable list with detail drawer. Show users, roles, district code, expires on. | Search, inspect, expire | iam.grants: API-IAM-016–020 |
| UI-IAM-05 | Staff access › Sessions | /sessions | Invalidate refresh access on staff suspension. | Filterable list with detail drawer. Show users, valid until, device ref. | Search, inspect, revoke | iam.sessions: API-IAM-021–027 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-001 | Register tenants | FR-001; BR-IAM-01 | A second BMC fails with 409. |
| AC-002 | Inspect tenants | FR-002 | Given two tenants records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-003 | Activate users | FR-003; BR-IAM-02 | Five imported profiles produce zero enabled logins. |
| AC-004 | Inspect users | FR-004 | Given two users records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-005 | Assign roles | FR-005; BR-IAM-03 | Adding approver to an intake clerk fails. |
| AC-006 | Inspect roles | FR-006 | Given two roles records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-007 | Expire grants | FR-007 | At midnight a grant ending yesterday returns 403. |
| AC-008 | Inspect grants | FR-008 | Given two grants records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-009 | Revoke sessions | FR-009 | Two open sessions both fail their next refresh. |
| AC-010 | Inspect sessions | FR-010 | Given two sessions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-001 | Register tenants | 1 | BR-IAM-01 | tenants | API-IAM-005 | UI-IAM-01 | AC-001 | AT-001 ; TS-001 |
| FR-002 | Inspect tenants | 1 | — | tenants | API-IAM-001, API-IAM-003 | UI-IAM-01 | AC-002 | AT-002 |
| FR-003 | Activate users | 1 | BR-IAM-02 | users | API-IAM-010 | UI-IAM-02 | AC-003 | AT-003 ; TS-002 |
| FR-004 | Inspect users | 1 | — | users | API-IAM-006, API-IAM-008 | UI-IAM-02 | AC-004 | AT-004 |
| FR-005 | Assign roles | 1 | BR-IAM-03 | roles | API-IAM-015 | UI-IAM-03 | AC-005 | AT-005 ; TS-003 |
| FR-006 | Inspect roles | 1 | — | roles | API-IAM-011, API-IAM-013 | UI-IAM-03 | AC-006 | AT-006 |
| FR-007 | Expire grants | 1 | — | grants | API-IAM-020 | UI-IAM-04 | AC-007 | AT-007 ; TS-004 |
| FR-008 | Inspect grants | 1 | — | grants | API-IAM-016, API-IAM-018 | UI-IAM-04 | AC-008 | AT-008 |
| FR-009 | Revoke sessions | 1 | — | sessions | API-IAM-025 | UI-IAM-05 | AC-009 | AT-009 ; TS-005 |
| FR-010 | Inspect sessions | 1 | — | sessions | API-IAM-021, API-IAM-023 | UI-IAM-05 | AC-010 | AT-010 |

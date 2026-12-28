# M13 Jurisdiction policies — build brief

- **Required Capabilities:** jurisdictions policy versions licence classes territories case policies
- **Depends on:** IAM, AUD
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-121 | M | Jurisdictions | The system shall bind each office to one jurisdiction, reporting time zone and licensing authority. **Acceptance:** AC-121 (Section 22). **Trace:** Rules: BR-JUR-01; Tables: jurisdictions; API: API-JUR-005, API-JUR-003; UI: UI-JUR-01 |
| FR-122 | M | Jurisdictions · Scope | The system shall reject any attempt to derive jurisdiction from the browser locale. **Acceptance:** AC-122 (Section 22). **Trace:** Rules: BR-JUR-01; Tables: jurisdictions; API: API-JUR-005, API-JUR-003; UI: UI-JUR-01 |
| FR-123 | M | Policy versions | The system shall require independent approval and a nonoverlapping half-open effective interval for each policy version. **Acceptance:** AC-123 (Section 22). **Trace:** Rules: BR-JUR-02; Tables: policy_versions; API: API-JUR-010, API-JUR-008; UI: UI-JUR-02 |
| FR-124 | M | Policy versions · Continuity | The system shall retain the signed policy reference on every submitted revision. **Acceptance:** AC-124 (Section 22). **Trace:** Rules: BR-JUR-02; Tables: policy_versions; API: API-JUR-010, API-JUR-008; UI: UI-JUR-02 |
| FR-125 | M | Licence classes | The system shall resolve permitted activities, required evidence and renewal window from the selected licence class. **Acceptance:** AC-125 (Section 22). **Trace:** Tables: licence_classes; API: API-JUR-015, API-JUR-013; UI: UI-JUR-03 |
| FR-126 | M | Licence classes · Policy check | The system shall require supervisor review for a change of permitted activity during renewal. **Acceptance:** AC-126 (Section 22). **Trace:** Tables: licence_classes; API: API-JUR-015, API-JUR-013; UI: UI-JUR-03 |
| FR-127 | M | Territories | The system shall support variable-depth administrative trees with a designated reporting level. **Acceptance:** AC-127 (Section 22). **Trace:** Tables: territories; API: API-JUR-020, API-JUR-018; UI: UI-JUR-04 |
| FR-128 | M | Territories · Validation | The system shall reject cycles and cross-authority parent references. **Acceptance:** AC-128 (Section 22). **Trace:** Tables: territories; API: API-JUR-020, API-JUR-018; UI: UI-JUR-04 |
| FR-129 | M | Case policies | The system shall recheck policy validity when a pending application reaches decision or issue. **Acceptance:** AC-129 (Section 22). **Trace:** Tables: case_policies; API: API-JUR-025, API-JUR-023; UI: UI-JUR-05 |
| FR-130 | M | Case policies · Audit | The system shall record the basis and authorized actor when a transition rule preserves an earlier policy. **Acceptance:** AC-130 (Section 22). **Trace:** Tables: case_policies; API: API-JUR-025, API-JUR-023; UI: UI-JUR-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-JUR-01 | Jurisdictions | Bind each office to one jurisdiction, reporting time zone and licensing authority. | Only the first authority appears in search and numbering. Escalate exceptions to the policy manager. |
| BR-JUR-02 | Policy versions | Require independent approval and a nonoverlapping half-open effective interval for each policy version. | Exactly version 2 applies at midnight. Escalate exceptions to the policy manager. |

## Database tables

### `jurisdictions`
_Jurisdictions. Used to bind each office to one jurisdiction, reporting time zone and licensing authority. Module: M13 Jurisdiction policies. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| activation_state | TEXT | — | N | — | Draft, approved, active or suspended. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for jurisdictions. Reject foreign tenant references. |
| country_code | TEXT | IDX | N | — | Country code for jurisdictions. Validate against the active profile. |
| zone_id | UUID | — | N | — | Zone id for jurisdictions. Validate against the active profile. |
| office_ref | TEXT | — | N | — | Office ref for jurisdictions. Validate against the active profile. |

### `policy_versions`
_Policy versions. Used to require independent approval and a nonoverlapping half-open effective interval for each policy version. Module: M13 Jurisdiction policies. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| created_by_user | UUID | — | N | — | Policy author for separation checks. |
| transition_rule | TEXT | — | N | — | Explicit treatment of pending cases. |
| licence_scope | TEXT | — | N | — | Class family for effective interval checks. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for policy versions. Reject foreign tenant references. |
| effective_at | TIMESTAMPTZ | IDX | N | — | Effective at for policy versions. Store UTC instant. |
| ends_at | TIMESTAMPTZ | IDX | Y | — | Ends at for policy versions. Store UTC instant. |
| approver_id | UUID | — | Y | — | Approver id for policy versions. Validate against the active profile. |
| evidence_ref | TEXT | — | N | — | Evidence ref for policy versions. Validate against the active profile. |
| version_no | INTEGER | — | N | — | Version no for policy versions. Validate against the active profile. |

### `licence_classes`
_Licence classes. Used to resolve permitted activities, required evidence and renewal window from the selected licence class. Module: M13 Jurisdiction policies. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| activity_codes | JSONB | — | N | — | List of activities covered by the authority decision. |
| policy_version_id | UUID | FK→policy_versions | N | — | Policy version id for licence classes. Reject foreign tenant references. |
| class_code | TEXT | IDX | N | — | Class code for licence classes. Validate against the active profile. |
| valid_months | INTEGER | — | N | — | Valid months for licence classes. Validate against the active profile. |
| renewal_days | INTEGER | — | N | — | Renewal days for licence classes. Validate against the active profile. |
| document_set | JSONB | — | N | — | Document set for licence classes. Validate against the active profile. |

### `territories`
_Territories. Used to support variable-depth administrative trees with a designated reporting level. Module: M13 Jurisdiction policies. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| reporting_level | BOOLEAN | — | N | — | True for the reporting ancestor at the configured depth. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for territories. Reject foreign tenant references. |
| parent_id | UUID | FK→territories | Y | — | Parent id for territories. Reject foreign tenant references. |
| level_no | INTEGER | — | N | — | Level no for territories. Validate against the active profile. |
| local_code | TEXT | IDX | N | — | Local code for territories. Validate against the active profile. |
| localized_labels | JSONB | — | N | — | Localized labels for territories. Validate against the active profile. |

### `case_policies`
_Case policies. Used to recheck policy validity when a pending application reaches decision or issue. Module: M13 Jurisdiction policies. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| submitted_policy_ref | UUID | — | N | — | Immutable reference to the policy in force on submission. |
| application_id | UUID | FK→applications | N | — | Application id for case policies. Reject foreign tenant references. |
| licence_class_id | UUID | FK→licence_classes | N | — | Licence class id for case policies. Reject foreign tenant references. |
| policy_version_id | UUID | FK→policy_versions | N | — | Policy version id for case policies. Reject foreign tenant references. |
| decision_basis | TEXT | — | Y | — | Decision basis for case policies. Validate against the active profile. |
| issue_basis | TEXT | — | Y | — | Issue basis for case policies. Validate against the active profile. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-JUR-001 | GET | /api/v1/jurisdictions | List jurisdictions (paged, filtered, sorted, scoped). | jur.jurisdictions:V | Query: page, page_size, sort, filter, q → 200 Page[JurisdictionListItem]; 401/403/422. |
| API-JUR-002 | POST | /api/v1/jurisdictions | Create jurisdictions (draft for documents). | jur.jurisdictions:C | JurisdictionCreate → 201 JurisdictionRead; 409 DUPLICATE_*, 422. |
| API-JUR-003 | GET | /api/v1/jurisdictions/{id} | Get one jurisdictions with lines and links. | jur.jurisdictions:V | → 200 JurisdictionRead; 404. |
| API-JUR-004 | PATCH | /api/v1/jurisdictions/{id} | Update jurisdictions (draft/editable fields only). | jur.jurisdictions:U | JurisdictionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-JUR-005 | POST | /api/v1/jurisdictions/{id}/activate | Activate action on jurisdictions. | jur.jurisdictions:M | ActivateRequest (row_version, parameters) → 200 JurisdictionRead; 409 INVALID_STATE, 422. |
| API-JUR-006 | GET | /api/v1/policy-versions | List policy versions (paged, filtered, sorted, scoped). | jur.policy_versions:V | Query: page, page_size, sort, filter, q → 200 Page[PolicyVersionListItem]; 401/403/422. |
| API-JUR-007 | POST | /api/v1/policy-versions | Create policy versions (draft for documents). | jur.policy_versions:C | PolicyVersionCreate → 201 PolicyVersionRead; 409 DUPLICATE_*, 422. |
| API-JUR-008 | GET | /api/v1/policy-versions/{id} | Get one policy versions with lines and links. | jur.policy_versions:V | → 200 PolicyVersionRead; 404. |
| API-JUR-009 | PATCH | /api/v1/policy-versions/{id} | Update policy versions (draft/editable fields only). | jur.policy_versions:U | PolicyVersionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-JUR-010 | POST | /api/v1/policy-versions/{id}/ratify | Ratify action on policy versions. | jur.policy_versions:A | RatifyRequest (row_version, parameters) → 200 PolicyVersionRead; 409 INVALID_STATE, 422. |
| API-JUR-011 | GET | /api/v1/licence-classes | List licence classes (paged, filtered, sorted, scoped). | jur.licence_classes:V | Query: page, page_size, sort, filter, q → 200 Page[LicenceClasseListItem]; 401/403/422. |
| API-JUR-012 | POST | /api/v1/licence-classes | Create licence classes (draft for documents). | jur.licence_classes:C | LicenceClasseCreate → 201 LicenceClasseRead; 409 DUPLICATE_*, 422. |
| API-JUR-013 | GET | /api/v1/licence-classes/{id} | Get one licence classes with lines and links. | jur.licence_classes:V | → 200 LicenceClasseRead; 404. |
| API-JUR-014 | PATCH | /api/v1/licence-classes/{id} | Update licence classes (draft/editable fields only). | jur.licence_classes:U | LicenceClasseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-JUR-015 | POST | /api/v1/licence-classes/{id}/validate | Validate action on licence classes. | jur.licence_classes:M | ValidateRequest (row_version, parameters) → 200 LicenceClasseRead; 409 INVALID_STATE, 422. |
| API-JUR-016 | GET | /api/v1/territories | List territories (paged, filtered, sorted, scoped). | jur.territories:V | Query: page, page_size, sort, filter, q → 200 Page[TerritorieListItem]; 401/403/422. |
| API-JUR-017 | POST | /api/v1/territories | Create territories (draft for documents). | jur.territories:C | TerritorieCreate → 201 TerritorieRead; 409 DUPLICATE_*, 422. |
| API-JUR-018 | GET | /api/v1/territories/{id} | Get one territories with lines and links. | jur.territories:V | → 200 TerritorieRead; 404. |
| API-JUR-019 | PATCH | /api/v1/territories/{id} | Update territories (draft/editable fields only). | jur.territories:U | TerritorieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-JUR-020 | POST | /api/v1/territories/{id}/resolve | Resolve action on territories. | jur.territories:M | ResolveRequest (row_version, parameters) → 200 TerritorieRead; 409 INVALID_STATE, 422. |
| API-JUR-021 | GET | /api/v1/case-policies | List case policies (paged, filtered, sorted, scoped). | jur.case_policies:V | Query: page, page_size, sort, filter, q → 200 Page[CasePolicieListItem]; 401/403/422. |
| API-JUR-022 | POST | /api/v1/case-policies | Create case policies (draft for documents). | jur.case_policies:C | CasePolicieCreate → 201 CasePolicieRead; 409 DUPLICATE_*, 422. |
| API-JUR-023 | GET | /api/v1/case-policies/{id} | Get one case policies with lines and links. | jur.case_policies:V | → 200 CasePolicieRead; 404. |
| API-JUR-024 | PATCH | /api/v1/case-policies/{id} | Update case policies (draft/editable fields only). | jur.case_policies:U | CasePolicieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-JUR-025 | POST | /api/v1/case-policies/{id}/bind | Bind action on case policies. | jur.case_policies:M | BindRequest (row_version, parameters) → 200 CasePolicieRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-JUR-01 | Jurisdiction policies › Jurisdictions | /jurisdictions | Bind each office to one jurisdiction, reporting time zone and licensing authority. | Scope and revision header. Show tenants, country code, zone id, office ref. | Activate both and search from the first office. Show the recorded outcome. | jur.jurisdictions: API-JUR-001–005 |
| UI-JUR-02 | Jurisdiction policies › Policy versions | /policy-versions | Require independent approval and a nonoverlapping half-open effective interval for each policy version. | Scope and revision header. Show jurisdictions, effective at, ends at, approver id, evidence ref, version no. | Publish version 2 and resolve the policy at the boundary. Show the recorded outcome. | jur.policy_versions: API-JUR-006–010 |
| UI-JUR-03 | Jurisdiction policies › Licence classes | /licence-classes | Resolve permitted activities, required evidence and renewal window from the selected licence class. | Scope and revision header. Show policy versions, class code, valid months, renewal days, document set. | Try renewal on 30 November and 1 December local time. Show the recorded outcome. | jur.licence_classes: API-JUR-011–015 |
| UI-JUR-04 | Jurisdiction policies › Territories | /territories | Support variable-depth administrative trees with a designated reporting level. | Scope and revision header. Show jurisdictions, parent id, level no, local code, localized labels. | Enter one complete premises address in each profile. Show the recorded outcome. | jur.territories: API-JUR-016–020 |
| UI-JUR-05 | Jurisdiction policies › Case policies | /case-policies | Recheck policy validity when a pending application reaches decision or issue. | Scope and revision header. Show applications, licence classes, policy versions, decision basis, issue basis. | Request issuance after the new policy takes effect. Show the recorded outcome. | jur.case_policies: API-JUR-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-121 | Jurisdictions | FR-121; BR-JUR-01 | Only the first authority appears in search and numbering. |
| AC-122 | Jurisdictions · Scope | FR-122; BR-JUR-01 | Switching from km to en leaves the authority ID unchanged. |
| AC-123 | Policy versions | FR-123; BR-JUR-02 | Exactly version 2 applies at midnight. |
| AC-124 | Policy versions · Continuity | FR-124; BR-JUR-02 | A case submitted under version 1 still shows that revision after version 2 starts. |
| AC-125 | Licence classes | FR-125 | The first attempt is early and the second is eligible. |
| AC-126 | Licence classes · Policy check | FR-126 | Adding one activity pauses automatic renewal and records the difference. |
| AC-127 | Territories | FR-127 | Both save without invented intermediate places. |
| AC-128 | Territories · Validation | FR-128 | Making a region its own ancestor returns 422 with no change. |
| AC-129 | Case policies | FR-129 | Issuance stops before allocation and the new requirement appears in review. |
| AC-130 | Case policies · Audit | FR-130 | The audit record resolves the original rule, transition clause and approving officer. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-121 | Jurisdictions | 1 | BR-JUR-01 | jurisdictions | API-JUR-005, API-JUR-003 | UI-JUR-01 | AC-121 | AT-121 ; TS-061 |
| FR-122 | Jurisdictions · Scope | 1 | BR-JUR-01 | jurisdictions | API-JUR-005, API-JUR-003 | UI-JUR-01 | AC-122 | AT-122 ; TS-061 |
| FR-123 | Policy versions | 1 | BR-JUR-02 | policy_versions | API-JUR-010, API-JUR-008 | UI-JUR-02 | AC-123 | AT-123 ; TS-062 |
| FR-124 | Policy versions · Continuity | 1 | BR-JUR-02 | policy_versions | API-JUR-010, API-JUR-008 | UI-JUR-02 | AC-124 | AT-124 ; TS-062 |
| FR-125 | Licence classes | 1 | — | licence_classes | API-JUR-015, API-JUR-013 | UI-JUR-03 | AC-125 | AT-125 ; TS-063 |
| FR-126 | Licence classes · Policy check | 1 | — | licence_classes | API-JUR-015, API-JUR-013 | UI-JUR-03 | AC-126 | AT-126 ; TS-063 |
| FR-127 | Territories | 1 | — | territories | API-JUR-020, API-JUR-018 | UI-JUR-04 | AC-127 | AT-127 ; TS-064 |
| FR-128 | Territories · Validation | 1 | — | territories | API-JUR-020, API-JUR-018 | UI-JUR-04 | AC-128 | AT-128 ; TS-064 |
| FR-129 | Case policies | 1 | — | case_policies | API-JUR-025, API-JUR-023 | UI-JUR-05 | AC-129 | AT-129 ; TS-065 |
| FR-130 | Case policies · Audit | 1 | — | case_policies | API-JUR-025, API-JUR-023 | UI-JUR-05 | AC-130 | AT-130 ; TS-065 |

# M14 Languages and formats — build brief

- **Required Capabilities:** locale packs name forms format profiles currency rules template reviews
- **Depends on:** JUR, IAM
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-131 | M | Locale packs | The system shall validate an ordered interface fallback chain without loops and preserve draft values across language changes. **Acceptance:** AC-131 (Section 22). **Trace:** Rules: BR-LOC-01; Tables: locale_packs; API: API-LOC-005, API-LOC-003; UI: UI-LOC-01 |
| FR-132 | M | Locale packs · Scope | The system shall mirror navigation in right-to-left mode while preserving reference order. **Acceptance:** AC-132 (Section 22). **Trace:** Rules: BR-LOC-01; Tables: locale_packs; API: API-LOC-005, API-LOC-003; UI: UI-LOC-01 |
| FR-133 | M | Name forms | The system shall store the verified full legal spelling for each applicable language without requiring two name parts. **Acceptance:** AC-133 (Section 22). **Trace:** Rules: BR-LOC-02; Tables: name_forms; API: API-LOC-010, API-LOC-008; UI: UI-LOC-02 |
| FR-134 | M | Name forms · Continuity | The system shall retain alternative search spellings separately from printable legal names. **Acceptance:** AC-134 (Section 22). **Trace:** Rules: BR-LOC-02; Tables: name_forms; API: API-LOC-010, API-LOC-008; UI: UI-LOC-02 |
| FR-135 | M | Format profiles | The system shall derive display dates from a civil date without moving the legal day when the viewer changes time zone. **Acceptance:** AC-135 (Section 22). **Trace:** Tables: format_profiles; API: API-LOC-015, API-LOC-013; UI: UI-LOC-03 |
| FR-136 | M | Format profiles · Policy check | The system shall calculate month boundaries in the office zone before converting them to UTC. **Acceptance:** AC-136 (Section 22). **Trace:** Tables: format_profiles; API: API-LOC-015, API-LOC-013; UI: UI-LOC-03 |
| FR-137 | M | Currency rules | The system shall quantize optional payment receipts on the server under the active currency rule. **Acceptance:** AC-137 (Section 22). **Trace:** Tables: currency_rules; API: API-LOC-020, API-LOC-018; UI: UI-LOC-04 |
| FR-138 | M | Currency rules · Validation | The system shall prevent aggregation across currencies without an approved conversion policy. **Acceptance:** AC-138 (Section 22). **Trace:** Tables: currency_rules; API: API-LOC-020, API-LOC-018; UI: UI-LOC-04 |
| FR-139 | M | Template reviews | The system shall require an approved proof for each mandatory document language and variant. **Acceptance:** AC-139 (Section 22). **Trace:** Tables: template_reviews; API: API-LOC-025, API-LOC-023; UI: UI-LOC-05 |
| FR-140 | M | Template reviews · Audit | The system shall verify text shaping and page fit with the longest approved name and address fixtures. **Acceptance:** AC-140 (Section 22). **Trace:** Tables: template_reviews; API: API-LOC-025, API-LOC-023; UI: UI-LOC-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-LOC-01 | Locale packs | Validate an ordered interface fallback chain without loops and preserve draft values across language changes. | The help label uses English and the same draft ID and entered names remain. Escalate exceptions to the localization lead. |
| BR-LOC-02 | Name forms | Store the verified full legal spelling for each applicable language without requiring two name parts. | One name appears without blank punctuation or a generated family name. Escalate exceptions to the localization lead. |

## Database tables

### `locale_packs`
_Locale packs. Used to validate an ordered interface fallback chain without loops and preserve draft values across language changes. Module: M14 Languages and formats. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for locale packs. Reject foreign tenant references. |
| language_tag | TEXT | — | N | — | Language tag for locale packs. Validate against the active profile. |
| direction | TEXT | — | N | — | Direction for locale packs. Validate against the active profile. |
| revision_no | INTEGER | — | N | — | Revision no for locale packs. Validate against the active profile. |
| fallback_tag | TEXT | — | Y | — | Fallback tag for locale packs. Validate against the active profile. |

### `name_forms`
_Name forms. Used to store the verified full legal spelling for each applicable language without requiring two name parts. Module: M14 Languages and formats. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for name forms. Reject foreign tenant references. |
| language_tag | TEXT | — | N | — | Language tag for name forms. Validate against the active profile. |
| display_name | TEXT | — | N | — | Display name for name forms. Validate against the active profile. |
| script_code | TEXT | IDX | N | — | Script code for name forms. Validate against the active profile. |
| verified_by | TEXT | — | N | — | Verified by for name forms. Validate against the active profile. |

### `format_profiles`
_Format profiles. Used to derive display dates from a civil date without moving the legal day when the viewer changes time zone. Module: M14 Languages and formats. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for format profiles. Reject foreign tenant references. |
| calendar_code | TEXT | IDX | N | — | Calendar code for format profiles. Validate against the active profile. |
| date_pattern | TEXT | — | N | — | Date pattern for format profiles. Validate against the active profile. |
| numbering_system | TEXT | — | N | — | Numbering system for format profiles. Validate against the active profile. |
| first_weekday | TEXT | — | N | — | First weekday for format profiles. Validate against the active profile. |

### `currency_rules`
_Currency rules. Used to quantize optional payment receipts on the server under the active currency rule. Module: M14 Languages and formats. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for currency rules. Reject foreign tenant references. |
| currency_code | TEXT | IDX | N | — | Currency code for currency rules. Validate against the active profile. |
| fraction_digits | INTEGER | — | N | — | Fraction digits for currency rules. Validate against the active profile. |
| rounding_mode | TEXT | — | N | — | Rounding mode for currency rules. Validate against the active profile. |
| effective_at | TIMESTAMPTZ | IDX | N | — | Effective at for currency rules. Store UTC instant. |

### `template_reviews`
_Template reviews. Used to require an approved proof for each mandatory document language and variant. Module: M14 Languages and formats. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| template_id | UUID | FK→templates | N | — | Template id for template reviews. Reject foreign tenant references. |
| locale_pack_id | UUID | FK→locale_packs | N | — | Locale pack id for template reviews. Reject foreign tenant references. |
| font_digest | TEXT | — | N | — | Font digest for template reviews. Validate against the active profile. |
| proof_ref | TEXT | — | Y | — | Proof ref for template reviews. Validate against the active profile. |
| reviewer_id | UUID | — | Y | — | Reviewer id for template reviews. Validate against the active profile. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LOC-001 | GET | /api/v1/locale-packs | List locale packs (paged, filtered, sorted, scoped). | loc.locale_packs:V | Query: page, page_size, sort, filter, q → 200 Page[LocalePackListItem]; 401/403/422. |
| API-LOC-002 | POST | /api/v1/locale-packs | Create locale packs (draft for documents). | loc.locale_packs:C | LocalePackCreate → 201 LocalePackRead; 409 DUPLICATE_*, 422. |
| API-LOC-003 | GET | /api/v1/locale-packs/{id} | Get one locale packs with lines and links. | loc.locale_packs:V | → 200 LocalePackRead; 404. |
| API-LOC-004 | PATCH | /api/v1/locale-packs/{id} | Update locale packs (draft/editable fields only). | loc.locale_packs:U | LocalePackUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LOC-005 | POST | /api/v1/locale-packs/{id}/publish | Publish action on locale packs. | loc.locale_packs:M | PublishRequest (row_version, parameters) → 200 LocalePackRead; 409 INVALID_STATE, 422. |
| API-LOC-006 | GET | /api/v1/name-forms | List name forms (paged, filtered, sorted, scoped). | loc.name_forms:V | Query: page, page_size, sort, filter, q → 200 Page[NameFormListItem]; 401/403/422. |
| API-LOC-007 | POST | /api/v1/name-forms | Create name forms (draft for documents). | loc.name_forms:C | NameFormCreate → 201 NameFormRead; 409 DUPLICATE_*, 422. |
| API-LOC-008 | GET | /api/v1/name-forms/{id} | Get one name forms with lines and links. | loc.name_forms:V | → 200 NameFormRead; 404. |
| API-LOC-009 | PATCH | /api/v1/name-forms/{id} | Update name forms (draft/editable fields only). | loc.name_forms:U | NameFormUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LOC-010 | POST | /api/v1/name-forms/{id}/verify | Verify action on name forms. | loc.name_forms:M | VerifyRequest (row_version, parameters) → 200 NameFormRead; 409 INVALID_STATE, 422. |
| API-LOC-011 | GET | /api/v1/format-profiles | List format profiles (paged, filtered, sorted, scoped). | loc.format_profiles:V | Query: page, page_size, sort, filter, q → 200 Page[FormatProfileListItem]; 401/403/422. |
| API-LOC-012 | POST | /api/v1/format-profiles | Create format profiles (draft for documents). | loc.format_profiles:C | FormatProfileCreate → 201 FormatProfileRead; 409 DUPLICATE_*, 422. |
| API-LOC-013 | GET | /api/v1/format-profiles/{id} | Get one format profiles with lines and links. | loc.format_profiles:V | → 200 FormatProfileRead; 404. |
| API-LOC-014 | PATCH | /api/v1/format-profiles/{id} | Update format profiles (draft/editable fields only). | loc.format_profiles:U | FormatProfileUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LOC-015 | POST | /api/v1/format-profiles/{id}/preview | Preview action on format profiles. | loc.format_profiles:M | PreviewRequest (row_version, parameters) → 200 FormatProfileRead; 409 INVALID_STATE, 422. |
| API-LOC-016 | GET | /api/v1/currency-rules | List currency rules (paged, filtered, sorted, scoped). | loc.currency_rules:V | Query: page, page_size, sort, filter, q → 200 Page[CurrencyRuleListItem]; 401/403/422. |
| API-LOC-017 | POST | /api/v1/currency-rules | Create currency rules (draft for documents). | loc.currency_rules:C | CurrencyRuleCreate → 201 CurrencyRuleRead; 409 DUPLICATE_*, 422. |
| API-LOC-018 | GET | /api/v1/currency-rules/{id} | Get one currency rules with lines and links. | loc.currency_rules:V | → 200 CurrencyRuleRead; 404. |
| API-LOC-019 | PATCH | /api/v1/currency-rules/{id} | Update currency rules (draft/editable fields only). | loc.currency_rules:U | CurrencyRuleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LOC-020 | POST | /api/v1/currency-rules/{id}/validate | Validate action on currency rules. | loc.currency_rules:M | ValidateRequest (row_version, parameters) → 200 CurrencyRuleRead; 409 INVALID_STATE, 422. |
| API-LOC-021 | GET | /api/v1/template-reviews | List template reviews (paged, filtered, sorted, scoped). | loc.template_reviews:V | Query: page, page_size, sort, filter, q → 200 Page[TemplateReviewListItem]; 401/403/422. |
| API-LOC-022 | POST | /api/v1/template-reviews | Create template reviews (draft for documents). | loc.template_reviews:C | TemplateReviewCreate → 201 TemplateReviewRead; 409 DUPLICATE_*, 422. |
| API-LOC-023 | GET | /api/v1/template-reviews/{id} | Get one template reviews with lines and links. | loc.template_reviews:V | → 200 TemplateReviewRead; 404. |
| API-LOC-024 | PATCH | /api/v1/template-reviews/{id} | Update template reviews (draft/editable fields only). | loc.template_reviews:U | TemplateReviewUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LOC-025 | POST | /api/v1/template-reviews/{id}/sign-proof | Sign proof action on template reviews. | loc.template_reviews:A | SignProofRequest (row_version, parameters) → 200 TemplateReviewRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LOC-01 | Languages and formats › Locale packs | /locale-packs | Validate an ordered interface fallback chain without loops and preserve draft values across language changes. | Scope and revision header. Show jurisdictions, language tag, direction, revision no, fallback tag. | Open a saved draft and switch to ar with one untranslated help label. Show the recorded outcome. | loc.locale_packs: API-LOC-001–005 |
| UI-LOC-02 | Languages and formats › Name forms | /name-forms | Store the verified full legal spelling for each applicable language without requiring two name parts. | Scope and revision header. Show customers, language tag, display name, script code, verified by. | Verify the name and preview a new application. Show the recorded outcome. | loc.name_forms: API-LOC-006–010 |
| UI-LOC-03 | Languages and formats › Format profiles | /format-profiles | Derive display dates from a civil date without moving the legal day when the viewer changes time zone. | Scope and revision header. Show jurisdictions, calendar code, date pattern, numbering system, first weekday. | Open the certificate from two browser time zones. Show the recorded outcome. | loc.format_profiles: API-LOC-011–015 |
| UI-LOC-04 | Languages and formats › Currency rules | /currency-rules | Quantize optional payment receipts on the server under the active currency rule. | Scope and revision header. Show jurisdictions, currency code, fraction digits, rounding mode, effective at. | Record the synthetic decimal amount 10.1250 in the test ledger adapter. Show the recorded outcome. | loc.currency_rules: API-LOC-016–020 |
| UI-LOC-05 | Languages and formats › Template reviews | /template-reviews | Require an approved proof for each mandatory document language and variant. | Scope and revision header. Show templates, locale packs, font digest, proof ref, reviewer id. | Attempt to release the bilingual renewal template. Show the recorded outcome. | loc.template_reviews: API-LOC-021–025 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-131 | Locale packs | FR-131; BR-LOC-01 | The help label uses English and the same draft ID and entered names remain. |
| AC-132 | Locale packs · Scope | FR-132; BR-LOC-01 | The test reference KH-007 retains its character order in preview and PDF. |
| AC-133 | Name forms | FR-133; BR-LOC-02 | One name appears without blank punctuation or a generated family name. |
| AC-134 | Name forms · Continuity | FR-134; BR-LOC-02 | A search alias never replaces the verified spelling on a certificate. |
| AC-135 | Format profiles | FR-135 | Both certificates preserve the same legal day and stored ISO date. |
| AC-136 | Format profiles · Policy check | FR-136 | A simulated 23-hour local day contains no duplicated or skipped case IDs. |
| AC-137 | Currency rules | FR-137 | The stored receipt amount is 10.13 USD and preserves the input and rule ID. |
| AC-138 | Currency rules · Validation | FR-138 | A USD 10.13 row and KHR 40000 row produce two independent totals. |
| AC-139 | Template reviews | FR-139 | Release is blocked and identifies the missing Khmer renewal proof. |
| AC-140 | Template reviews · Audit | FR-140 | The proof renders all test glyphs inside the print area at full scale. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-131 | Locale packs | 1 | BR-LOC-01 | locale_packs | API-LOC-005, API-LOC-003 | UI-LOC-01 | AC-131 | AT-131 ; TS-066 |
| FR-132 | Locale packs · Scope | 1 | BR-LOC-01 | locale_packs | API-LOC-005, API-LOC-003 | UI-LOC-01 | AC-132 | AT-132 ; TS-066 |
| FR-133 | Name forms | 1 | BR-LOC-02 | name_forms | API-LOC-010, API-LOC-008 | UI-LOC-02 | AC-133 | AT-133 ; TS-067 |
| FR-134 | Name forms · Continuity | 1 | BR-LOC-02 | name_forms | API-LOC-010, API-LOC-008 | UI-LOC-02 | AC-134 | AT-134 ; TS-067 |
| FR-135 | Format profiles | 1 | — | format_profiles | API-LOC-015, API-LOC-013 | UI-LOC-03 | AC-135 | AT-135 ; TS-068 |
| FR-136 | Format profiles · Policy check | 1 | — | format_profiles | API-LOC-015, API-LOC-013 | UI-LOC-03 | AC-136 | AT-136 ; TS-068 |
| FR-137 | Currency rules | 1 | — | currency_rules | API-LOC-020, API-LOC-018 | UI-LOC-04 | AC-137 | AT-137 ; TS-069 |
| FR-138 | Currency rules · Validation | 1 | — | currency_rules | API-LOC-020, API-LOC-018 | UI-LOC-04 | AC-138 | AT-138 ; TS-069 |
| FR-139 | Template reviews | 1 | — | template_reviews | API-LOC-025, API-LOC-023 | UI-LOC-05 | AC-139 | AT-139 ; TS-070 |
| FR-140 | Template reviews · Audit | 1 | — | template_reviews | API-LOC-025, API-LOC-023 | UI-LOC-05 | AC-140 | AT-140 ; TS-070 |

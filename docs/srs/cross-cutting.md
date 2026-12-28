# Cross-cutting requirements — ICT_BMC_Money_Changer_Business_Licensing_System_SRS_v2.0

## Roles

| Code | Role | Description |
|---|---|---|
| ADMI | Administrator | Responsible for Staff access |
| REGI | Registrar | Responsible for Administrative geography, Document production |
| INTA | Intake clerk | Responsible for Applicant register, Business premises, Application intake, Annual renewal |
| REVI | Reviewer | Responsible for Case review |
| APPR | Approver | Responsible for Licence letters, Case review |
| ANAL | Analyst | Responsible for Monthly reporting |
| MIGR | Migration lead | Responsible for Access migration |
| AUDI | Auditor | Responsible for Oversight and retention |
| POLI | Policy manager | Publish an authority profile |
| LANG | Localization lead | Release a translated certificate |
| PRIV | Privacy officer | Handle a personal data request |
| OPER | Operations lead | Recover an authority service |

## Role-by-module permission matrix

| Role | IAM | GEO | CUS | SIT | APP | REV | LIC | REN | DOC | RPT | MIG | AUD | JUR | LOC | GOV | OPS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Administrator | VCUAM | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Registrar | — | VCUAM | — | — | V | — | V | — | VCUAM | — | — | — | V | VA | — | — |
| Intake clerk | — | V | VCUAM | VCUAM | VCUAM | — | V | VCUAM | — | — | — | — | VCM | VCM | — | — |
| Reviewer | — | — | V | V | V | VCUM | — | V | — | — | — | — | V | V | — | — |
| Approver | — | — | — | — | V | VA | VCUAM | V | — | — | — | — | VA | V | — | — |
| Analyst | — | V | — | — | — | — | V | — | — | VCUAM | — | — | V | V | — | — |
| Migration lead | — | — | — | — | — | — | — | — | — | — | VCUAM | — | — | — | — | — |
| Auditor | — | — | — | — | — | V | V | — | — | V | V | VCUAM | V | V | V | V |
| Policy manager | — | — | — | — | — | — | — | — | — | — | — | V | VCUM | — | — | — |
| Localization lead | — | — | — | — | — | — | — | — | — | — | — | V | — | VCUM | — | — |
| Privacy officer | — | — | V | — | — | — | — | — | — | — | — | V | — | — | VCUMA | — |
| Operations lead | V | — | — | — | — | — | — | — | — | — | — | V | — | — | — | VCUMA |

## Non-functional requirements

| NFR ID | Category | Attribute | Measurable Requirement Specification |
|---|---|---|---|
| NFR-01 | Performance | Database performance | All list queries use indexed predicates; no query in the reference workload exceeds 200 ms at the reference data volume; slow-query log threshold 500 ms with alerting. |
| NFR-02 | Availability | Service availability | Proposed cloud SLA: 99.5% monthly availability excluding announced maintenance windows (Sunday 00:00–04:00 office time by default); on-premises availability depends on customer infrastructure. |
| NFR-03 | Availability | Planned maintenance | Database migrations run with zero-downtime patterns (expand/contract); maintenance windows announced ≥ 72 hours in advance through in-app notification. |
| NFR-04 | Reliability | Data durability | No loss of committed transactions: PostgreSQL synchronous commit on; WAL archived continuously to encrypted object storage. |
| NFR-05 | Reliability | Recovery point objective | Proposed RPO ≤ 15 minutes (cloud) using continuous WAL archiving; on-premises RPO ≤ 24 hours minimum with daily backups, ≤ 15 minutes if WAL archiving is enabled. |
| NFR-06 | Reliability | Recovery time objective | Proposed RTO ≤ 4 hours for full restoration of a tenant or installation; documented runbook tested quarterly. |
| NFR-07 | Reliability | Idempotency | All state-changing endpoints marked idempotent accept an Idempotency-Key header; replays within 24 hours return the original response without side effects. |
| NFR-08 | Reliability | Background job resilience | Jobs retry up to 3 times with exponential backoff; failures are visible in Settings › Integrations & Data and alert administrators. |
| NFR-09 | Scalability | Horizontal scaling | API and worker containers are stateless and scale horizontally; sessions stored in PostgreSQL/Redis; file storage in S3-compatible storage. |
| NFR-10 | Maintainability | Modular monolith boundaries | Each module is a Python package with its own routers, services, repositories and schemas; cross-module calls use published service interfaces or domain events; import-linter rules enforce boundaries in CI. |
| NFR-11 | Maintainability | Database migrations | All schema changes via Alembic with reviewed migration scripts; every migration reversible or accompanied by a documented forward-fix; migrations tested on a production-size anonymized dataset before release. |
| NFR-12 | Maintainability | API versioning | Prefix /api/v1; breaking changes only in a new version; deprecations announced ≥ 6 months before removal; OpenAPI document generated on every build. |
| NFR-13 | Accessibility | WCAG conformance | Target WCAG 2.2 Level AA for contrast, keyboard access, focus visibility, labels and error identification; verified with automated axe checks and manual review of key screens. |
| NFR-14 | Compatibility | Browser support | Latest two major versions of Chrome, Edge, Firefox and Safari (desktop) and Chrome on Android and Safari on iOS; Internet Explorer not supported. |
| NFR-15 | Localization | Khmer Unicode rendering | All UI text, PDFs, Excel exports and e-mails render Khmer Unicode correctly (no broken subscript consonants or vowel signs) using Noto Sans Khmer embedded in PDFs; verified by visual regression tests on a Khmer sample text set. |
| NFR-16 | Localization | Bilingual content | All user-facing strings externalized in next-intl message files (en, km); missing Khmer interface help keys fall back to English and are reported in CI; translations reviewed by a native Khmer business user. |
| NFR-17 | Localization | Number, date and time formats | Dates displayed per user locale with the authority zone, initially Asia/Phnom_Penh; stored as UTC TIMESTAMPTZ; KHR amounts displayed without decimals with ៛ symbol; USD with 2 decimals. |
| NFR-18 | Data | Monetary precision | All amounts NUMERIC(18,4); unit costs NUMERIC(18,6); exchange rates NUMERIC(18,8); FLOAT/DOUBLE prohibited in schema (CI check) and in calculations (Decimal only). |
| NFR-19 | Auditability | Audit coverage | Events of BR-AUD-01 are logged with user, time, IP, before/after values (masked for sensitive fields). |
| NFR-20 | Operability | Health checks | Liveness and readiness endpoints for API and workers; container restart on failed liveness; load balancer removes unready instances. |
| NFR-21 | Backup | Backup schedule | Daily full logical/physical backup and continuous WAL archiving; object storage versioning; backups encrypted with AES-256 and stored in a separate location; retention 35 daily, 12 monthly. |
| NFR-22 | Deployment | Containerization | All services built as Docker images with pinned versions, non-root users and health checks; Docker Compose for single-server/on-premises; same images deployable to a container orchestrator for cloud. |
| NFR-23 | Deployment | Environment parity | Development, test, staging and production use identical images; configuration only via environment variables and secrets (Appendix J). |
| NFR-24 | Supportability | Error diagnostics | Every error response includes a request_id; support can trace the request in logs without accessing business data. |
| NFR-25 | Performance | Peak window | Test with 50 concurrent staff, 100,000 applicants and 500,000 letters per authority. |
| NFR-26 | Performance | Letter lookup | Exact number search must return in 300 ms at p95 over 1,000 searches at peak load. |
| NFR-27 | Performance | Issue latency | Commit 95% of approved letters in 2 seconds excluding PDF creation. |
| NFR-28 | Performance | District report | Generate a 10,000 row CSV in 30 seconds or less in a background worker. |
| NFR-29 | Reliability | Number contention | Simulate 100 concurrent unique approvals and verify 100 distinct numbers. |
| NFR-30 | Reliability | Worker restart | Terminate the worker after upload and verify a retry exposes only one certificate. |
| NFR-31 | Data | Unicode | Round trip all four bilingual name components without truncation across JSON, PDF and export. |
| NFR-32 | Data | Migration | Account for every source key before enabling issue operations. |
| NFR-33 | Usability | Intake | At least 9 of 10 trained clerks shall complete a new request in 5 minutes using prepared evidence. |
| NFR-34 | Usability | Correction | Return focus to the first invalid field on all applicant and premises forms. |
| NFR-35 | Compatibility | Print | Test both certificate variants at 100% A4 scale with no clipped Khmer marks. |
| NFR-36 | Compatibility | Tablet | At 768 px the decision panel shall retain the reason and action controls without horizontal scrolling. |
| NFR-37 | Privacy | Masking | Show at most four trailing national ID characters outside authorized detail views. |
| NFR-38 | Auditability | Reconstruction | From one letter ID retrieve its approver, print history and sealed revision in under 30 seconds. |
| NFR-39 | Backup | Recovery drill | Restore monthly into isolation and match every sealed digest and series high-water value. |
| NFR-40 | Deployment | Local operation | Run intake, decision and printing without public network access for one business day. |
| NFR-41 | Maintainability | Tests | Require 90% branch coverage for number allocation, renewal linking and report cutoffs. |
| NFR-42 | Scalability | Isolation | Run two authorities with overlapping letter numbers and verify no mixed export rows. |
| NFR-43 | Scalability | Concurrent authorities | Exercise ten authorities with 50 active staff each for 30 minutes. Keep p95 exact licence lookup below 500 ms and record zero scope errors. |
| NFR-44 | Reliability | Promotion safety | During 20 simulated network partitions, allow at most one writer per authority. Reconcile all committed numbers after each recovery. |
| NFR-45 | Availability | Enterprise option | For the redundant service tier target 99.9% availability per authority over each calendar month including planned outages. In a 30-day month the budget is 43 minutes 12 seconds. |
| NFR-46 | Backup | Regional drill | Quarterly, restore every enabled storage class inside its permitted region. Require a signed result for all classes before reactivation. |
| NFR-47 | Operability | Detection | Within five minutes of a failed promotion, page the duty lead with authority, site, checkpoint and incident ID. Do not include applicant details. |
| NFR-48 | Localization | Text expansion | Double all navigation label lengths and test 360, 768 and 1440 CSS pixels. No save or authorize action may disappear or overlap. |
| NFR-49 | Accessibility | Keyboard-only completion | Complete intake, correction, review, issue and download using keyboard only. No focus traps. Announce each status and associate every error with its control. |
| NFR-50 | Accessibility | Zoom and reflow | At 400% zoom from 1280 CSS pixels, allow horizontal scrolling only inside labelled two-dimensional tables and document previews. Keep all controls reachable. |
| NFR-51 | Privacy | Restore suppression | Before restoring access, compare every completed erasure against restored data. Zero erased identities may reappear in search, exports or cached views. |
| NFR-52 | Data | Office boundary tests | Run 12 monthly closings for both pilot profiles with cases immediately before and at each boundary. Each case belongs to exactly one period. |

## Security requirements

| SEC ID | Category | Attribute | Measurable Requirement Specification |
|---|---|---|---|
| SEC-01 | Authentication | Password hashing | Passwords hashed with Argon2id (memory ≥ 64 MiB, iterations ≥ 3, parallelism 1, parameters reviewed annually per OWASP Password Storage Cheat Sheet); plaintext never logged or stored. |
| SEC-02 | Authentication | Token lifecycle | Access JWT lifetime ≤ 15 minutes signed with asymmetric keys (EdDSA or RS256) rotated at least every 90 days with key ID (kid); refresh tokens opaque, rotated on use, stored hashed, revocable; reuse detection revokes the family. |
| SEC-03 | Authentication | Session security | Refresh token cookie HttpOnly, Secure, SameSite=Strict, path-scoped; idle timeout 30 minutes (proposed), absolute 12 hours; concurrent session limit configurable. |
| SEC-04 | Authentication | Brute-force protection | Account lockout and IP throttling per FR; generic error messages; CAPTCHA after 3 failures from a new device (optional). |
| SEC-05 | Authorization | Data isolation | PostgreSQL row-level security on all tenant tables using session variables set per transaction from the verified token; application DB role is not a superuser and cannot bypass RLS; cross-tenant access tests in CI. |
| SEC-06 | Authorization | Field-level security | Serialization layer removes restricted fields based on permissions (Section 16.4); exports and PDFs use the same serializers. |
| SEC-07 | Transport | TLS encryption | TLS 1.2 minimum, TLS 1.3 preferred, modern cipher suites only, HSTS max-age ≥ 1 year with includeSubDomains; HTTP redirected to HTTPS; internal service traffic on private networks, TLS for external databases. |
| SEC-08 | Web | CORS configuration | CORS allows only the configured frontend origins (CORS_ALLOWED_ORIGINS, no wildcard with credentials), allowed methods and headers explicitly listed; preflight cached ≤ 10 minutes. |
| SEC-09 | Web | CSRF protection | State-changing requests authenticated by bearer token in Authorization header; cookie-based refresh endpoint protected by SameSite=Strict plus a CSRF token (double-submit) and Origin header validation. |
| SEC-10 | Web | XSS prevention | React output encoding by default; no dangerouslySetInnerHTML except sanitized content via DOMPurify; Content-Security-Policy with nonces, no unsafe-inline scripts; templates for PDFs and e-mails rendered in sandboxed Jinja2 with autoescape. |
| SEC-11 | Web | Security headers | CSP, X-Content-Type-Options: nosniff, Referrer-Policy: strict-origin-when-cross-origin, Permissions-Policy, frame-ancestors none (except configured embedding). |
| SEC-12 | Data | SQL injection prevention | All database access through SQLAlchemy parameterized queries; raw SQL only via text() with bound parameters and code review; dynamic sorting/filtering restricted to allow-listed columns. |
| SEC-13 | Data | Secrets management | Secrets supplied via Docker secrets or a secrets manager (e.g. HashiCorp Vault or cloud KMS); never in images, repositories or logs; secret scanning in CI (gitleaks). |
| SEC-14 | Data | Backup encryption | Backups encrypted before leaving the host; keys stored separately from backups; restore requires two-person approval in production. |
| SEC-15 | API | Rate limiting | Per-user and per-IP rate limits in Redis (proposed: 300 requests/minute per user, 30/minute for auth endpoints, 10/minute for exports); 429 responses with Retry-After. |
| SEC-16 | API | Input validation | All request bodies validated by Pydantic v2 schemas with strict types, length limits and enumerations; unknown fields rejected (extra="forbid"); maximum request size 10 MB (except uploads). |
| SEC-17 | Files | Secure file uploads | Allow-listed extensions and verified MIME by magic bytes; size limits; malware scan (ClamAV) before availability; files stored outside web root with random keys; downloads via short-lived signed URLs; image re-encoding to strip metadata. |
| SEC-18 | Audit | Audit log protection | INSERT-only audit table with hash chain (BR-AUD-01), replicated to write-once storage; daily verification; alerts on verification failure. |
| SEC-19 | Audit | Security event monitoring | Alerts for repeated login failures, privilege changes, MFA resets, exports of personal data above threshold, and RLS violations. |
| SEC-20 | Supply chain | Dependency vulnerability management | Automated scanning of Python (pip-audit), Node (npm audit / OSV) and container images (Trivy) on every build; critical vulnerabilities fixed within 7 days, high within 30 days; SBOM produced per release (CycloneDX). |
| SEC-21 | Supply chain | Secure SDLC | Threat model per module before implementation; mandatory code review; SAST (Semgrep/Bandit) in CI; DAST (OWASP ZAP baseline) against staging before release. |
| SEC-22 | Verification | OWASP alignment | Controls verified against OWASP ASVS 5.0 Level 2 (released May 2025) and mapped to the OWASP Top 10:2025 categories (current edition per owasp.org), including A03 Software Supply Chain Failures and A10 Mishandling of Exceptional Conditions; penetration test by an independent party before production go-live. |
| SEC-23 | Operations | Least privilege infrastructure | Containers run as non-root with read-only filesystems where possible; database application role limited to DML on application schema; admin access via bastion with MFA. |
| SEC-24 | Operations | Logging hygiene | Logs exclude passwords, tokens, card numbers and bank account numbers; personal data masked; log retention 90 days online, 1 year archived (proposed). |
| SEC-25 | Web | Customer link security | Customer progress and estimate approval links use signed, random tokens (≥ 128 bits), expire (default 7 days after delivery), expose only customer-visible data, are rate limited and log IP and time of approvals. |
| SEC-26 | Privacy | Personal data protection | Personal data processed only for defined purposes; access restricted; data export and correction supported (FR); applicable rules for every jurisdiction to be confirmed by legal adviser (Appendix M). |
| SEC-27 | Multi-tenancy | Tenant support access | Platform operators cannot access tenant business data without a time-boxed, tenant-approved support grant; all actions under the grant are audited and visible to the tenant. |
| SEC-28 | Authentication | Staff sign-in | Require a second factor for every staff session and revoke all tokens on suspension. |
| SEC-29 | Authorization | Scope | Deny ungranted endpoint actions and verify district membership on every request. |
| SEC-30 | Authorization | Decision | Disallow a submitter or reviewer from authorizing their own revision. |
| SEC-31 | Data | Legacy credentials | Exclude the password field from extraction, exception payloads and logs. |
| SEC-32 | Data | Documents | Authorize each download before issuing a single-object link valid for at most 15 minutes. |
| SEC-33 | Data | Encryption | Encrypt database volumes and object storage. Keep identity encryption keys separate from stored data. |
| SEC-34 | Audit | Sensitive reads | Record identity unmasking, print and export with actor, purpose and timestamp. |
| SEC-35 | Migration | Quarantine | Restrict unresolved source records to migration staff. Do not execute imported VBA. |
| SEC-36 | Reporting | CSV safety | Neutralize formula-leading characters in spreadsheet exports and test with a synthetic trading name. |
| SEC-37 | Federation | Issuer binding | Match issuer and subject to one active local identity. Exercise unknown, suspended and unassigned identities before activation. All three must be denied. |
| SEC-38 | Authorization | Export processing | Re-evaluate the grant when the export worker starts and again at download. A revoked staff member receives no bytes. |
| SEC-39 | Authorization | Independent review | Reject a release when the policy author and ratifier, disclosure preparer and releaser, or recovery operator and verifier are the same person. |
| SEC-40 | Audit | Regional support | Require an approved, expiring support case and record every privileged action. End access at expiry even if a session is open. |
| SEC-41 | Privacy | Recovery artifacts | Compare all backup and replica locations to the dataset allowlist daily. A mismatch blocks the affected transfer and creates an incident. |

## Status transitions (all)

| Document table | Module | Allowed transitions |
|---|---|---|
| applications | M05 Application intake | draft → submitted → reviewed → approved → issued; submitted → returned → submitted; reviewed → refused |
| letters | M07 Licence letters | pending → issued → superseded; issued → voided; imported → verified |
| renewals | M08 Annual renewal | draft → linked → checked → submitted → completed; submitted → refused |

## Report logic

| Report ID | Formulas and logic | Source tables | Permission | Grouping and totals | Currency treatment |
|---|---|---|---|---|---|
| RPT-01 | Count distinct record IDs | tenants | iam.tenants:V | Authority, period | None |
| RPT-02 | Count distinct record IDs | provinces | geo.provinces:V | Authority, period | None |
| RPT-03 | Count distinct record IDs | customers | cus.customers:V | Authority, period | None |
| RPT-04 | Count distinct record IDs | companies | sit.companies:V | Authority, period | None |
| RPT-05 | Count distinct record IDs | operation_years | app.operation_years:V | Authority, period | None |
| RPT-06 | Count distinct record IDs | assignments | rev.assignments:V | Authority, period | None |
| RPT-07 | Count distinct record IDs | number_series | lic.number_series:V | Authority, period | None |
| RPT-08 | Count distinct record IDs | renewals | ren.renewals:V | Authority, period | None |
| RPT-09 | Count distinct record IDs | templates | doc.templates:V | Authority, period | None |
| RPT-10 | Count distinct record IDs | periods | rpt.periods:V | Authority, period | None |
| RPT-11 | Sum new_count + renewal_count | district_totals | rpt.district_totals:V | Authority, period | None |
| RPT-12 | Count distinct record IDs | monthly_rows | rpt.monthly_rows:V | Authority, period | None |
| RPT-13 | Count distinct record IDs | report_runs | rpt.report_runs:V | Authority, period | None |
| RPT-14 | Count distinct record IDs | batches | mig.batches:V | Authority, period | None |
| RPT-15 | Count distinct record IDs | events | aud.events:V | Authority, period | None |
| RPT-16 | Count active approved versions per class. Flag any count other than one. | jurisdictions, policy_versions, licence_classes | jur.policy_versions:V | Office, class | None |
| RPT-17 | Required language and variant pairs minus approved pairs | locale_packs, template_reviews, templates | loc.template_reviews:V | Form, language | None |
| RPT-18 | Count distinct open requests past deadline. Suppress identity fields. | privacy_cases, disclosures | gov.privacy_cases:V | Authority, state | None |
| RPT-19 | Compare restored_at minus started_at against tier target. Flag missing evidence. | service_sites, recovery_runs, residency_rules | ops.recovery_runs:V | Site, drill | None |

## Navigation groups

| Navigation group | Screens |
|---|---|
| Staff access | Tenants (UI-IAM-01); Users (UI-IAM-02); Roles (UI-IAM-03); Grants (UI-IAM-04); Sessions (UI-IAM-05) |
| Administrative geography | Provinces (UI-GEO-01); Districts (UI-GEO-02); Communes (UI-GEO-03); Villages (UI-GEO-04); Geo Changes (UI-GEO-05) |
| Applicant register | Customers (UI-CUS-01); Identities (UI-CUS-02); Addresses (UI-CUS-03); Aliases (UI-CUS-04); Duplicate Cases (UI-CUS-05) |
| Business premises | Companies (UI-SIT-01); Stores (UI-SIT-02); Site Addresses (UI-SIT-03); Site Changes (UI-SIT-04); Site Checks (UI-SIT-05) |
| Application intake | Operation Years (UI-APP-01); Applications (UI-APP-02); Requirements (UI-APP-03); Evidence (UI-APP-04); Submissions (UI-APP-05) |
| Case review | Assignments (UI-REV-01); Findings (UI-REV-02); Corrections (UI-REV-03); Recommendations (UI-REV-04); Decisions (UI-REV-05) |
| Licence letters | Number Series (UI-LIC-01); Letters (UI-LIC-02); Letter Snapshots (UI-LIC-03); Voids (UI-LIC-04); Replacements (UI-LIC-05) |
| Annual renewal | Renewals (UI-REN-01); Eligibility (UI-REN-02); Year Links (UI-REN-03); Renewal Diffs (UI-REN-04); Successions (UI-REN-05) |
| Document production | Templates (UI-DOC-01); Certificates (UI-DOC-02); Receipts (UI-DOC-03); Print Jobs (UI-DOC-04); Reprints (UI-DOC-05) |
| Monthly reporting | Periods (UI-RPT-01); District Totals (UI-RPT-02); Monthly Rows (UI-RPT-03); Report Runs (UI-RPT-04); Exports (UI-RPT-05) |
| Access migration | Batches (UI-MIG-01); Source Rows (UI-MIG-02); Crosswalks (UI-MIG-03); Exceptions (UI-MIG-04); Reconciliations (UI-MIG-05) |
| Oversight and retention | Events (UI-AUD-01); Access Reviews (UI-AUD-02); Holds (UI-AUD-03); Retention Rules (UI-AUD-04); Disposals (UI-AUD-05) |
| Login | Login (UI-AUT-01) |
| Jurisdiction policies | Jurisdictions (UI-JUR-01); Policy versions (UI-JUR-02); Licence classes (UI-JUR-03); Territories (UI-JUR-04); Case policies (UI-JUR-05) |
| Languages and formats | Locale packs (UI-LOC-01); Name forms (UI-LOC-02); Format profiles (UI-LOC-03); Currency rules (UI-LOC-04); Template reviews (UI-LOC-05) |
| Privacy and data governance | Data policies (UI-GOV-01); Residency rules (UI-GOV-02); Privacy cases (UI-GOV-03); Disclosures (UI-GOV-04); Erasure jobs (UI-GOV-05) |
| Enterprise operations | Identity providers (UI-OPS-01); Provisioning events (UI-OPS-02); Service sites (UI-OPS-03); Recovery runs (UI-OPS-04); Incident records (UI-OPS-05) |

## Screen inventory / sitemap

| Screen ID | Module | Sidebar path | Route |
|---|---|---|---|
| UI-IAM-01 | M01 Staff access | Staff access › Tenants | /tenants |
| UI-IAM-02 | M01 Staff access | Staff access › Users | /users |
| UI-IAM-03 | M01 Staff access | Staff access › Roles | /roles |
| UI-IAM-04 | M01 Staff access | Staff access › Grants | /grants |
| UI-IAM-05 | M01 Staff access | Staff access › Sessions | /sessions |
| UI-GEO-01 | M02 Administrative geography | Administrative geography › Provinces | /provinces |
| UI-GEO-02 | M02 Administrative geography | Administrative geography › Districts | /districts |
| UI-GEO-03 | M02 Administrative geography | Administrative geography › Communes | /communes |
| UI-GEO-04 | M02 Administrative geography | Administrative geography › Villages | /villages |
| UI-GEO-05 | M02 Administrative geography | Administrative geography › Geo Changes | /geo-changes |
| UI-CUS-01 | M03 Applicant register | Applicant register › Customers | /customers |
| UI-CUS-02 | M03 Applicant register | Applicant register › Identities | /identities |
| UI-CUS-03 | M03 Applicant register | Applicant register › Addresses | /addresses |
| UI-CUS-04 | M03 Applicant register | Applicant register › Aliases | /aliases |
| UI-CUS-05 | M03 Applicant register | Applicant register › Duplicate Cases | /duplicate-cases |
| UI-SIT-01 | M04 Business premises | Business premises › Companies | /companies |
| UI-SIT-02 | M04 Business premises | Business premises › Stores | /stores |
| UI-SIT-03 | M04 Business premises | Business premises › Site Addresses | /site-addresses |
| UI-SIT-04 | M04 Business premises | Business premises › Site Changes | /site-changes |
| UI-SIT-05 | M04 Business premises | Business premises › Site Checks | /site-checks |
| UI-APP-01 | M05 Application intake | Application intake › Operation Years | /operation-years |
| UI-APP-02 | M05 Application intake | Application intake › Applications | /applications |
| UI-APP-03 | M05 Application intake | Application intake › Requirements | /requirements |
| UI-APP-04 | M05 Application intake | Application intake › Evidence | /evidence |
| UI-APP-05 | M05 Application intake | Application intake › Submissions | /submissions |
| UI-REV-01 | M06 Case review | Case review › Assignments | /assignments |
| UI-REV-02 | M06 Case review | Case review › Findings | /findings |
| UI-REV-03 | M06 Case review | Case review › Corrections | /corrections |
| UI-REV-04 | M06 Case review | Case review › Recommendations | /recommendations |
| UI-REV-05 | M06 Case review | Case review › Decisions | /decisions |
| UI-LIC-01 | M07 Licence letters | Licence letters › Number Series | /number-series |
| UI-LIC-02 | M07 Licence letters | Licence letters › Letters | /letters |
| UI-LIC-03 | M07 Licence letters | Licence letters › Letter Snapshots | /letter-snapshots |
| UI-LIC-04 | M07 Licence letters | Licence letters › Voids | /voids |
| UI-LIC-05 | M07 Licence letters | Licence letters › Replacements | /replacements |
| UI-REN-01 | M08 Annual renewal | Annual renewal › Renewals | /renewals |
| UI-REN-02 | M08 Annual renewal | Annual renewal › Eligibility | /eligibility |
| UI-REN-03 | M08 Annual renewal | Annual renewal › Year Links | /year-links |
| UI-REN-04 | M08 Annual renewal | Annual renewal › Renewal Diffs | /renewal-diffs |
| UI-REN-05 | M08 Annual renewal | Annual renewal › Successions | /successions |
| UI-DOC-01 | M09 Document production | Document production › Templates | /templates |
| UI-DOC-02 | M09 Document production | Document production › Certificates | /certificates |
| UI-DOC-03 | M09 Document production | Document production › Receipts | /receipts |
| UI-DOC-04 | M09 Document production | Document production › Print Jobs | /print-jobs |
| UI-DOC-05 | M09 Document production | Document production › Reprints | /reprints |
| UI-RPT-01 | M10 Monthly reporting | Monthly reporting › Periods | /periods |
| UI-RPT-02 | M10 Monthly reporting | Monthly reporting › District Totals | /district-totals |
| UI-RPT-03 | M10 Monthly reporting | Monthly reporting › Monthly Rows | /monthly-rows |
| UI-RPT-04 | M10 Monthly reporting | Monthly reporting › Report Runs | /report-runs |
| UI-RPT-05 | M10 Monthly reporting | Monthly reporting › Exports | /exports |
| UI-MIG-01 | M11 Access migration | Access migration › Batches | /batches |
| UI-MIG-02 | M11 Access migration | Access migration › Source Rows | /source-rows |
| UI-MIG-03 | M11 Access migration | Access migration › Crosswalks | /crosswalks |
| UI-MIG-04 | M11 Access migration | Access migration › Exceptions | /exceptions |
| UI-MIG-05 | M11 Access migration | Access migration › Reconciliations | /reconciliations |
| UI-AUD-01 | M12 Oversight and retention | Oversight and retention › Events | /events |
| UI-AUD-02 | M12 Oversight and retention | Oversight and retention › Access Reviews | /access-reviews |
| UI-AUD-03 | M12 Oversight and retention | Oversight and retention › Holds | /holds |
| UI-AUD-04 | M12 Oversight and retention | Oversight and retention › Retention Rules | /retention-rules |
| UI-AUD-05 | M12 Oversight and retention | Oversight and retention › Disposals | /disposals |
| UI-AUT-01 | M01 Staff access | Login | /login |
| UI-JUR-01 | M13 Jurisdiction policies | Jurisdiction policies › Jurisdictions | /jurisdictions |
| UI-JUR-02 | M13 Jurisdiction policies | Jurisdiction policies › Policy versions | /policy-versions |
| UI-JUR-03 | M13 Jurisdiction policies | Jurisdiction policies › Licence classes | /licence-classes |
| UI-JUR-04 | M13 Jurisdiction policies | Jurisdiction policies › Territories | /territories |
| UI-JUR-05 | M13 Jurisdiction policies | Jurisdiction policies › Case policies | /case-policies |
| UI-LOC-01 | M14 Languages and formats | Languages and formats › Locale packs | /locale-packs |
| UI-LOC-02 | M14 Languages and formats | Languages and formats › Name forms | /name-forms |
| UI-LOC-03 | M14 Languages and formats | Languages and formats › Format profiles | /format-profiles |
| UI-LOC-04 | M14 Languages and formats | Languages and formats › Currency rules | /currency-rules |
| UI-LOC-05 | M14 Languages and formats | Languages and formats › Template reviews | /template-reviews |
| UI-GOV-01 | M15 Privacy and data governance | Privacy and data governance › Data policies | /data-policies |
| UI-GOV-02 | M15 Privacy and data governance | Privacy and data governance › Residency rules | /residency-rules |
| UI-GOV-03 | M15 Privacy and data governance | Privacy and data governance › Privacy cases | /privacy-cases |
| UI-GOV-04 | M15 Privacy and data governance | Privacy and data governance › Disclosures | /disclosures |
| UI-GOV-05 | M15 Privacy and data governance | Privacy and data governance › Erasure jobs | /erasure-jobs |
| UI-OPS-01 | M16 Enterprise operations | Enterprise operations › Identity providers | /identity-providers |
| UI-OPS-02 | M16 Enterprise operations | Enterprise operations › Provisioning events | /provisioning-events |
| UI-OPS-03 | M16 Enterprise operations | Enterprise operations › Service sites | /service-sites |
| UI-OPS-04 | M16 Enterprise operations | Enterprise operations › Recovery runs | /recovery-runs |
| UI-OPS-05 | M16 Enterprise operations | Enterprise operations › Incident records | /incident-records |

## Workflows

### 13.1 WF-01 Application through monthly close
| Element | Specification |
|---|---|
| Actors | Intake clerk, reviewer, approver, registrar, analyst |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Applicant requests a licence. |
| Main flow | (1) Register the applicant and confirm store location. (2) Choose new or renewal and verify the prior number for renewals. (3) Submit evidence and resolve findings. (4) Obtain an independent decision and issue the numbered letter. (5) Seal the certificate, log printing and reconcile the monthly district count. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) Return incomplete evidence before numbering. |
| Document statuses | draft → submitted → reviewed → approved → issued; submitted → returned → submitted; reviewed → refused |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | customers, stores, applications, decisions, letters, certificates, monthly_rows |
| Accounting | No automatic journal. |
| Related functional requirements | FR-043, FR-063, FR-083 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | One approved case appears once in its issue district. |

### 13.2 WF-02 Administrative geography
| Element | Specification |
|---|---|
| Actors | Registrar |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Provinces selected. |
| Main flow | (1) Retain source branch codes including leading zeros. (2) Filter districts by the selected parent province. (3) Reject a commune outside the selected district. (4) Distinguish duplicate village names by commune and source id. (5) Preserve issued address snapshots when a locality changes name. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) Choosing P2 removes D1 of P1. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | provinces districts communes villages geo_changes |
| Accounting | No automatic journal. |
| Related functional requirements | FR-011, FR-013, FR-015, FR-017, FR-019 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | A 2026 reprint retains the original village after a 2027 rename. |

### 13.3 WF-03 Applicant register
| Element | Specification |
|---|---|
| Actors | Intake clerk |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Customers selected. |
| Main flow | (1) Flag a future birth date without imposing an age threshold. (2) Compare normalized identity keys within the authority without exposing full numbers. (3) Maintain birth and current residence as independent paths. (4) Find alternate english spellings without replacing khmer legal names. (5) Require a recorded decision before linking suspected duplicates. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) Two identical keys yield one masked candidate. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | customers identities addresses aliases duplicate_cases |
| Accounting | No automatic journal. |
| Related functional requirements | FR-021, FR-023, FR-025, FR-027, FR-029 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | Two applicants sharing a phone remain distinct until review. |

### 13.4 WF-04 Business premises
| Element | Specification |
|---|---|
| Actors | Intake clerk |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Companies selected. |
| Main flow | (1) Preserve the exact business name used on the application. (2) Retain separate khmer and english stall numbers. (3) Block certification when either required address rendering is absent. (4) Version relocation independently from the owner’s residence. (5) Record premises findings against the inspected location version. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) 007 and ០០៧ appear in their respective layouts. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | companies stores site_addresses site_changes site_checks |
| Accounting | No automatic journal. |
| Related functional requirements | FR-031, FR-033, FR-035, FR-037, FR-039 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | A move after inspection invalidates the old result. |

### 13.5 WF-05 Application intake
| Element | Specification |
|---|---|
| Actors | Intake clerk |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Operation years selected. |
| Main flow | (1) Reject overlapping submission windows for the same licence year. (2) Require an open year and a store belonging to the applicant. (3) Version separate new and renewal checklists. (4) Bind a clean attachment to exactly one checklist position. (5) Capture the submitted revision and prevent subsequent edits to it. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) Store S2 owned by another person returns 422. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | operation_years applications requirements evidence submissions |
| Accounting | No automatic journal. |
| Related functional requirements | FR-041, FR-043, FR-045, FR-047, FR-049 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | Correcting revision 1 creates revision 2. |

### 13.6 WF-06 Case review
| Element | Specification |
|---|---|
| Actors | Reviewer |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Assignments selected. |
| Main flow | (1) Allow only one active reviewer for a revision. (2) Block recommendation while any mandatory defect is open. (3) Require a response and a reviewer confirmation for each defect. (4) Bind the recommendation to the exact examined revision. (5) Require an independent approver and a reason for refusal. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) One unresolved stall mismatch blocks clearance. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | assignments findings corrections recommendations decisions |
| Accounting | No automatic journal. |
| Related functional requirements | FR-051, FR-053, FR-055, FR-057, FR-059 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | The submitting officer receives 403 on self-approval. |

### 13.7 WF-07 Licence letters
| Element | Specification |
|---|---|
| Actors | Approver |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Number series selected. |
| Main flow | (1) Allocate numbers atomically within the approved series. (2) Issue once per approved decision and retain the original letter number on retry. (3) Freeze names, premises, dates and both descriptions together. (4) Retain a cancelled number with its explanation and prohibit reuse. (5) Retain both letters when correcting a printed certificate. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) Two identical requests create one letter. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | number_series letters letter_snapshots voids replacements |
| Accounting | No automatic journal. |
| Related functional requirements | FR-061, FR-063, FR-065, FR-067, FR-069 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | A replacement points back to one superseded original. |

### 13.8 WF-08 Annual renewal
| Element | Specification |
|---|---|
| Actors | Intake clerk |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Renewals selected. |
| Main flow | (1) Resolve the prior number to a single verified predecessor. (2) Compare predecessor owner and store before renewal. (3) Require the target year to follow the predecessor year chronologically. (4) Highlight every changed bilingual premises field before submission. (5) Preserve prior coverage until the successor is issued. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) A different owner sends the case to review. |
| Document statuses | draft → linked → checked → submitted → completed; submitted → refused |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | renewals eligibility year_links renewal_diffs successions |
| Accounting | No automatic journal. |
| Related functional requirements | FR-071, FR-073, FR-075, FR-077, FR-079 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | A rejected 2027 request leaves 2026 history unchanged. |

### 13.9 WF-09 Document production
| Element | Specification |
|---|---|
| Actors | Registrar |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Templates selected. |
| Main flow | (1) Distinguish new requests from renewal forms by template code. (2) Produce a certificate only from a sealed letter and approved layout. (3) Distinguish an acknowledgement from a payment receipt. (4) Restrict printing to approved versions and record copy count. (5) Require a reason and mark duplicate copies visibly. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) An unsealed letter produces no PDF. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | templates certificates receipts print_jobs reprints |
| Accounting | No automatic journal. |
| Related functional requirements | FR-081, FR-083, FR-085, FR-087, FR-089 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | A second print displays COPY with the original reference. |

### 13.10 WF-10 Monthly reporting
| Element | Specification |
|---|---|
| Actors | Analyst |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Periods selected. |
| Main flow | (1) Use local month boundaries with an exclusive upper limit. (2) Group by the district captured at issue time. (3) Assign stable descending sequence by source letter id for legacy comparisons. (4) Record filters and cutoff before producing district summaries. (5) Expire the download grant independently of the report. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) Seven new and three renewals give ten in D1. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | periods district_totals monthly_rows report_runs exports |
| Accounting | No automatic journal. |
| Related functional requirements | FR-091, FR-093, FR-095, FR-097, FR-099 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | A 15 minute grant fails at minute 15. |

### 13.11 WF-11 Access migration
| Element | Specification |
|---|---|
| Actors | Migration lead |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Batches selected. |
| Main flow | (1) Recognize a previously staged access snapshot by digest. (2) Separate zero status from a verified approval. (3) Namespace each source key by table before assigning uuids. (4) Quarantine a broken reference without inventing a customer. (5) Balance imported and held rows for each source table. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) 114 zero-status rows produce zero inferred approvals. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | batches source_rows crosswalks exceptions reconciliations |
| Accounting | No automatic journal. |
| Related functional requirements | FR-101, FR-103, FR-105, FR-107, FR-109 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | 112 loaded plus 2 held reconcile to 114. |

### 13.12 WF-12 Oversight and retention
| Element | Specification |
|---|---|
| Actors | Auditor |
| Preconditions | Valid district scope and active staff session. |
| Trigger | Events selected. |
| Main flow | (1) Correlate a letter issue with decision and actor without logging national numbers. (2) Flag grants retained after a division transfer. (3) Prevent disposal during an active records hold. (4) Disable automatic deletion until a retention schedule is approved. (5) Recheck active holds immediately before removal. |
| Alternative flows | (A1) Resume at the last verified record after correction. |
| Exceptions | (E1) Two old district grants appear as two exceptions. |
| Document statuses | Recorded → checked → retained |
| Approval gates | Enforce actor scope and revision match. |
| Database changes | events access_reviews holds retention_rules disposals |
| Accounting | No automatic journal. |
| Related functional requirements | FR-111, FR-113, FR-115, FR-117, FR-119 |
| Audit requirements | Capture actor, object ID, request ID and outcome. |
| Acceptance criteria | A hold arriving after scheduling cancels the removal. |

### 13.13 WF-13 Publish an authority profile
| Element | Specification |
|---|---|
| Actors | Policy manager and independent reviewer |
| Preconditions | Authenticated staff and a configured authority. |
| Trigger | A new authority requests a pilot |
| Main flow | (1) Select the office, authority and zone. (2) Define effective dates and configure licence classes. (3) Check territorial paths and attach the approved legal review. (4) Have an independent approver ratify the version. (5) Resolve a test case and activate the office only after passing release gates. |
| Alternative flows | (A1) A local reviewer rejects the template and returns the profile to draft |
| Exceptions | (E1) No approved version exists at issue time. Stop issuance and notify the registrar |
| Document statuses | Opened → assessed → verified → closed |
| Approval gates | Require independent confirmation before release. |
| Database changes | jurisdictions policy_versions licence_classes territories case_policies |
| Accounting | No funds move during this workflow. |
| Related functional requirements | FR-121, FR-122, FR-123, FR-124, FR-125, FR-126, FR-127, FR-128, FR-129, FR-130 |
| Audit requirements | Capture evidence, decision, actor and policy revision. |
| Acceptance criteria | One approved version covers each instant for a given authority and licence class |

### 13.14 WF-14 Release a translated certificate
| Element | Specification |
|---|---|
| Actors | Localization lead and independent reviewer |
| Preconditions | Authenticated staff and a configured authority. |
| Trigger | A registrar requests a new certificate language |
| Main flow | (1) Select required languages and reading direction. (2) Load verified names and date formats. (3) Preview the currency and calendar fixtures. (4) Produce proofs for every official document variant. (5) Record a registrar signature and publish the language revision. |
| Alternative flows | (A1) The clerk uses an available interface fallback and continues drafting |
| Exceptions | (E1) A required official string is missing. Keep the template unpublished |
| Document statuses | Opened → assessed → verified → closed |
| Approval gates | Require independent confirmation before release. |
| Database changes | locale_packs name_forms format_profiles currency_rules template_reviews |
| Accounting | No funds move during this workflow. |
| Related functional requirements | FR-131, FR-132, FR-133, FR-134, FR-135, FR-136, FR-137, FR-138, FR-139, FR-140 |
| Audit requirements | Capture evidence, decision, actor and policy revision. |
| Acceptance criteria | One signed language revision and the exact font set can be identified from each issued PDF |

### 13.15 WF-15 Handle a personal data request
| Element | Specification |
|---|---|
| Actors | Privacy officer and independent reviewer |
| Preconditions | Authenticated staff and a configured authority. |
| Trigger | A verified applicant requests a copy and correction |
| Main flow | (1) Verify the request and the processing purpose. (2) Locate subject records within permitted regions. (3) Calculate the response deadline and record the decision. (4) Release approved fields or schedule eligible erasure. (5) Log delivery or disposal and list deferred items. |
| Alternative flows | (A1) A held document remains sealed and the officer records an amendment |
| Exceptions | (E1) Identity evidence is insufficient. Return no personal fields |
| Document statuses | Opened → assessed → verified → closed |
| Approval gates | Require independent confirmation before release. |
| Database changes | data_policies residency_rules privacy_cases disclosures erasure_jobs |
| Accounting | No funds move during this workflow. |
| Related functional requirements | FR-141, FR-142, FR-143, FR-144, FR-145, FR-146, FR-147, FR-148, FR-149, FR-150 |
| Audit requirements | Capture evidence, decision, actor and policy revision. |
| Acceptance criteria | The case closes with a decision, delivery log and a list of withheld fields |

### 13.16 WF-16 Recover an authority service
| Element | Specification |
|---|---|
| Actors | Operations lead and independent reviewer |
| Preconditions | Authenticated staff and a configured authority. |
| Trigger | The primary database becomes unavailable during issuance |
| Main flow | (1) Declare the incident and pause issue writes. (2) Check residency and fence the failed writer. (3) Promote the eligible standby and restore the last checkpoint. (4) Reconcile users, series, snapshots and deletion records. (5) Reopen after dual confirmation and notify the incident owner. |
| Alternative flows | (A1) An in-region standby takes over after fencing the primary |
| Exceptions | (E1) No eligible standby exists. Keep writes paused and escalate to the incident lead |
| Document statuses | Opened → assessed → verified → closed |
| Approval gates | Require independent confirmation before release. |
| Database changes | identity_providers provisioning_events service_sites recovery_runs incident_records |
| Accounting | No funds move during this workflow. |
| Related functional requirements | FR-151, FR-152, FR-153, FR-154, FR-155, FR-156, FR-157, FR-158, FR-159, FR-160 |
| Audit requirements | Capture evidence, decision, actor and policy revision. |
| Acceptance criteria | One letter remains per committed decision after replay and no record crosses a region boundary |

## Acceptance criteria not tied to one module

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-NFR-01 | Performance: Database performance | NFR-01 | All list queries use indexed predicates; no query in the reference workload exceeds 200 ms at the reference data volume; slow-query log threshold 500 ms with alerting. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-02 | Availability: Service availability | NFR-02 | Proposed cloud SLA: 99.5% monthly availability excluding announced maintenance windows (Sunday 00:00–04:00 office time by default); on-premises availability depends on customer infrastructure. Verified by: Monitoring report over a 30-day pilot. |
| AC-NFR-03 | Availability: Planned maintenance | NFR-03 | Database migrations run with zero-downtime patterns (expand/contract); maintenance windows announced ≥ 72 hours in advance through in-app notification. Verified by: Monitoring report over a 30-day pilot. |
| AC-NFR-04 | Reliability: Data durability | NFR-04 | No loss of committed transactions: PostgreSQL synchronous commit on; WAL archived continuously to encrypted object storage. Verified by: Fault-injection and restore tests. |
| AC-NFR-05 | Reliability: Recovery point objective | NFR-05 | Proposed RPO ≤ 15 minutes (cloud) using continuous WAL archiving; on-premises RPO ≤ 24 hours minimum with daily backups, ≤ 15 minutes if WAL archiving is enabled. Verified by: Fault-injection and restore tests. |
| AC-NFR-06 | Reliability: Recovery time objective | NFR-06 | Proposed RTO ≤ 4 hours for full restoration of a tenant or installation; documented runbook tested quarterly. Verified by: Fault-injection and restore tests. |
| AC-NFR-07 | Reliability: Idempotency | NFR-07 | All state-changing endpoints marked idempotent accept an Idempotency-Key header; replays within 24 hours return the original response without side effects. Verified by: Fault-injection and restore tests. |
| AC-NFR-08 | Reliability: Background job resilience | NFR-08 | Jobs retry up to 3 times with exponential backoff; failures are visible in Settings › Integrations & Data and alert administrators. Verified by: Fault-injection and restore tests. |
| AC-NFR-09 | Scalability: Horizontal scaling | NFR-09 | API and worker containers are stateless and scale horizontally; sessions stored in PostgreSQL/Redis; file storage in S3-compatible storage. Verified by: Scale-out test adding API replicas. |
| AC-NFR-10 | Maintainability: Modular monolith boundaries | NFR-10 | Each module is a Python package with its own routers, services, repositories and schemas; cross-module calls use published service interfaces or domain events; import-linter rules enforce boundaries in CI. Verified by: CI quality gates and code review checklist. |
| AC-NFR-11 | Maintainability: Database migrations | NFR-11 | All schema changes via Alembic with reviewed migration scripts; every migration reversible or accompanied by a documented forward-fix; migrations tested on a production-size anonymized dataset before release. Verified by: CI quality gates and code review checklist. |
| AC-NFR-12 | Maintainability: API versioning | NFR-12 | Prefix /api/v1; breaking changes only in a new version; deprecations announced ≥ 6 months before removal; OpenAPI document generated on every build. Verified by: CI quality gates and code review checklist. |
| AC-NFR-13 | Accessibility: WCAG conformance | NFR-13 | Target WCAG 2.2 Level AA for contrast, keyboard access, focus visibility, labels and error identification; verified with automated axe checks and manual review of key screens. Verified by: axe automated scan and manual keyboard review. |
| AC-NFR-14 | Compatibility: Browser support | NFR-14 | Latest two major versions of Chrome, Edge, Firefox and Safari (desktop) and Chrome on Android and Safari on iOS; Internet Explorer not supported. Verified by: Cross-browser and device test matrix. |
| AC-NFR-15 | Localization: Khmer Unicode rendering | NFR-15 | All UI text, PDFs, Excel exports and e-mails render Khmer Unicode correctly (no broken subscript consonants or vowel signs) using Noto Sans Khmer embedded in PDFs; verified by visual regression tests on a Khmer sample text set. Verified by: Visual regression with Khmer sample set; native review. |
| AC-NFR-16 | Localization: Bilingual content | NFR-16 | All user-facing strings externalized in next-intl message files (en, km); missing Khmer interface help keys fall back to English and are reported in CI; translations reviewed by a native Khmer business user. Verified by: Visual regression with Khmer sample set; native review. |
| AC-NFR-17 | Localization: Number, date and time formats | NFR-17 | Dates displayed per user locale with the authority zone, initially Asia/Phnom_Penh; stored as UTC TIMESTAMPTZ; KHR amounts displayed without decimals with ៛ symbol; USD with 2 decimals. Verified by: Visual regression with Khmer sample set; native review. |
| AC-NFR-18 | Data: Monetary precision | NFR-18 | All amounts NUMERIC(18,4); unit costs NUMERIC(18,6); exchange rates NUMERIC(18,8); FLOAT/DOUBLE prohibited in schema (CI check) and in calculations (Decimal only). Verified by: Schema CI check and unit tests. |
| AC-NFR-19 | Auditability: Audit coverage | NFR-19 | Events of BR-AUD-01 are logged with user, time, IP, before/after values (masked for sensitive fields). Verified by: Audit coverage test per event type. |
| AC-NFR-20 | Operability: Health checks | NFR-20 | Liveness and readiness endpoints for API and workers; container restart on failed liveness; load balancer removes unready instances. Verified by: Dashboard and alert test. |
| AC-NFR-21 | Backup: Backup schedule | NFR-21 | Daily full logical/physical backup and continuous WAL archiving; object storage versioning; backups encrypted with AES-256 and stored in a separate location; retention 35 daily, 12 monthly. Verified by: Monthly restore test record. |
| AC-NFR-22 | Deployment: Containerization | NFR-22 | All services built as Docker images with pinned versions, non-root users and health checks; Docker Compose for single-server/on-premises; same images deployable to a container orchestrator for cloud. Verified by: Image scan and deployment rehearsal. |
| AC-NFR-23 | Deployment: Environment parity | NFR-23 | Development, test, staging and production use identical images; configuration only via environment variables and secrets (Appendix J). Verified by: Image scan and deployment rehearsal. |
| AC-NFR-24 | Supportability: Error diagnostics | NFR-24 | Every error response includes a request_id; support can trace the request in logs without accessing business data. Verified by: Error trace exercise. |
| AC-NFR-25 | Performance: Peak window | NFR-25 | Test with 50 concurrent staff, 100,000 applicants and 500,000 letters per authority. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-26 | Performance: Letter lookup | NFR-26 | Exact number search must return in 300 ms at p95 over 1,000 searches at peak load. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-27 | Performance: Issue latency | NFR-27 | Commit 95% of approved letters in 2 seconds excluding PDF creation. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-28 | Performance: District report | NFR-28 | Generate a 10,000 row CSV in 30 seconds or less in a background worker. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-29 | Reliability: Number contention | NFR-29 | Simulate 100 concurrent unique approvals and verify 100 distinct numbers. Verified by: Fault-injection and restore tests. |
| AC-NFR-30 | Reliability: Worker restart | NFR-30 | Terminate the worker after upload and verify a retry exposes only one certificate. Verified by: Fault-injection and restore tests. |
| AC-NFR-31 | Data: Unicode | NFR-31 | Round trip all four bilingual name components without truncation across JSON, PDF and export. Verified by: Schema CI check and unit tests. |
| AC-NFR-32 | Data: Migration | NFR-32 | Account for every source key before enabling issue operations. Verified by: Schema CI check and unit tests. |
| AC-NFR-33 | Usability: Intake | NFR-33 | At least 9 of 10 trained clerks shall complete a new request in 5 minutes using prepared evidence. Verified by: UAT timed tasks with 5 trained users. |
| AC-NFR-34 | Usability: Correction | NFR-34 | Return focus to the first invalid field on all applicant and premises forms. Verified by: UAT timed tasks with 5 trained users. |
| AC-NFR-35 | Compatibility: Print | NFR-35 | Test both certificate variants at 100% A4 scale with no clipped Khmer marks. Verified by: Cross-browser and device test matrix. |
| AC-NFR-36 | Compatibility: Tablet | NFR-36 | At 768 px the decision panel shall retain the reason and action controls without horizontal scrolling. Verified by: Cross-browser and device test matrix. |
| AC-NFR-37 | Privacy: Masking | NFR-37 | Show at most four trailing national ID characters outside authorized detail views. Verified by: Access review and log inspection. |
| AC-NFR-38 | Auditability: Reconstruction | NFR-38 | From one letter ID retrieve its approver, print history and sealed revision in under 30 seconds. Verified by: Audit coverage test per event type. |
| AC-NFR-39 | Backup: Recovery drill | NFR-39 | Restore monthly into isolation and match every sealed digest and series high-water value. Verified by: Monthly restore test record. |
| AC-NFR-40 | Deployment: Local operation | NFR-40 | Run intake, decision and printing without public network access for one business day. Verified by: Image scan and deployment rehearsal. |
| AC-NFR-41 | Maintainability: Tests | NFR-41 | Require 90% branch coverage for number allocation, renewal linking and report cutoffs. Verified by: CI quality gates and code review checklist. |
| AC-NFR-42 | Scalability: Isolation | NFR-42 | Run two authorities with overlapping letter numbers and verify no mixed export rows. Verified by: Scale-out test adding API replicas. |
| AC-NFR-43 | Scalability: Concurrent authorities | NFR-43 | Exercise ten authorities with 50 active staff each for 30 minutes. Keep p95 exact licence lookup below 500 ms and record zero scope errors. Verified by: Scale-out test adding API replicas. |
| AC-NFR-44 | Reliability: Promotion safety | NFR-44 | During 20 simulated network partitions, allow at most one writer per authority. Reconcile all committed numbers after each recovery. Verified by: Fault-injection and restore tests. |
| AC-NFR-45 | Availability: Enterprise option | NFR-45 | For the redundant service tier target 99.9% availability per authority over each calendar month including planned outages. In a 30-day month the budget is 43 minutes 12 seconds. Verified by: Monitoring report over a 30-day pilot. |
| AC-NFR-46 | Backup: Regional drill | NFR-46 | Quarterly, restore every enabled storage class inside its permitted region. Require a signed result for all classes before reactivation. Verified by: Monthly restore test record. |
| AC-NFR-47 | Operability: Detection | NFR-47 | Within five minutes of a failed promotion, page the duty lead with authority, site, checkpoint and incident ID. Do not include applicant details. Verified by: Dashboard and alert test. |
| AC-NFR-48 | Localization: Text expansion | NFR-48 | Double all navigation label lengths and test 360, 768 and 1440 CSS pixels. No save or authorize action may disappear or overlap. Verified by: Visual regression with Khmer sample set; native review. |
| AC-NFR-49 | Accessibility: Keyboard-only completion | NFR-49 | Complete intake, correction, review, issue and download using keyboard only. No focus traps. Announce each status and associate every error with its control. Verified by: axe automated scan and manual keyboard review. |
| AC-NFR-50 | Accessibility: Zoom and reflow | NFR-50 | At 400% zoom from 1280 CSS pixels, allow horizontal scrolling only inside labelled two-dimensional tables and document previews. Keep all controls reachable. Verified by: axe automated scan and manual keyboard review. |
| AC-NFR-51 | Privacy: Restore suppression | NFR-51 | Before restoring access, compare every completed erasure against restored data. Zero erased identities may reappear in search, exports or cached views. Verified by: Access review and log inspection. |
| AC-NFR-52 | Data: Office boundary tests | NFR-52 | Run 12 monthly closings for both pilot profiles with cases immediately before and at each boundary. Each case belongs to exactly one period. Verified by: Schema CI check and unit tests. |
| AC-SEC-01 | Authentication: Password hashing | SEC-01 | Passwords hashed with Argon2id (memory ≥ 64 MiB, iterations ≥ 3, parallelism 1, parameters reviewed annually per OWASP Password Storage Cheat Sheet); plaintext never logged or stored. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-02 | Authentication: Token lifecycle | SEC-02 | Access JWT lifetime ≤ 15 minutes signed with asymmetric keys (EdDSA or RS256) rotated at least every 90 days with key ID (kid); refresh tokens opaque, rotated on use, stored hashed, revocable; reuse detection revokes the family. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-03 | Authentication: Session security | SEC-03 | Refresh token cookie HttpOnly, Secure, SameSite=Strict, path-scoped; idle timeout 30 minutes (proposed), absolute 12 hours; concurrent session limit configurable. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-04 | Authentication: Brute-force protection | SEC-04 | Account lockout and IP throttling per FR; generic error messages; CAPTCHA after 3 failures from a new device (optional). Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-05 | Authorization: Data isolation | SEC-05 | PostgreSQL row-level security on all tenant tables using session variables set per transaction from the verified token; application DB role is not a superuser and cannot bypass RLS; cross-tenant access tests in CI. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-06 | Authorization: Field-level security | SEC-06 | Serialization layer removes restricted fields based on permissions (Section 16.4); exports and PDFs use the same serializers. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-07 | Transport: TLS encryption | SEC-07 | TLS 1.2 minimum, TLS 1.3 preferred, modern cipher suites only, HSTS max-age ≥ 1 year with includeSubDomains; HTTP redirected to HTTPS; internal service traffic on private networks, TLS for external databases. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-08 | Web: CORS configuration | SEC-08 | CORS allows only the configured frontend origins (CORS_ALLOWED_ORIGINS, no wildcard with credentials), allowed methods and headers explicitly listed; preflight cached ≤ 10 minutes. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-09 | Web: CSRF protection | SEC-09 | State-changing requests authenticated by bearer token in Authorization header; cookie-based refresh endpoint protected by SameSite=Strict plus a CSRF token (double-submit) and Origin header validation. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-10 | Web: XSS prevention | SEC-10 | React output encoding by default; no dangerouslySetInnerHTML except sanitized content via DOMPurify; Content-Security-Policy with nonces, no unsafe-inline scripts; templates for PDFs and e-mails rendered in sandboxed Jinja2 with autoescape. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-11 | Web: Security headers | SEC-11 | CSP, X-Content-Type-Options: nosniff, Referrer-Policy: strict-origin-when-cross-origin, Permissions-Policy, frame-ancestors none (except configured embedding). Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-12 | Data: SQL injection prevention | SEC-12 | All database access through SQLAlchemy parameterized queries; raw SQL only via text() with bound parameters and code review; dynamic sorting/filtering restricted to allow-listed columns. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-13 | Data: Secrets management | SEC-13 | Secrets supplied via Docker secrets or a secrets manager (e.g. HashiCorp Vault or cloud KMS); never in images, repositories or logs; secret scanning in CI (gitleaks). Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-14 | Data: Backup encryption | SEC-14 | Backups encrypted before leaving the host; keys stored separately from backups; restore requires two-person approval in production. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-15 | API: Rate limiting | SEC-15 | Per-user and per-IP rate limits in Redis (proposed: 300 requests/minute per user, 30/minute for auth endpoints, 10/minute for exports); 429 responses with Retry-After. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-16 | API: Input validation | SEC-16 | All request bodies validated by Pydantic v2 schemas with strict types, length limits and enumerations; unknown fields rejected (extra="forbid"); maximum request size 10 MB (except uploads). Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-17 | Files: Secure file uploads | SEC-17 | Allow-listed extensions and verified MIME by magic bytes; size limits; malware scan (ClamAV) before availability; files stored outside web root with random keys; downloads via short-lived signed URLs; image re-encoding to strip metadata. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-18 | Audit: Audit log protection | SEC-18 | INSERT-only audit table with hash chain (BR-AUD-01), replicated to write-once storage; daily verification; alerts on verification failure. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-19 | Audit: Security event monitoring | SEC-19 | Alerts for repeated login failures, privilege changes, MFA resets, exports of personal data above threshold, and RLS violations. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-20 | Supply chain: Dependency vulnerability management | SEC-20 | Automated scanning of Python (pip-audit), Node (npm audit / OSV) and container images (Trivy) on every build; critical vulnerabilities fixed within 7 days, high within 30 days; SBOM produced per release (CycloneDX). Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-21 | Supply chain: Secure SDLC | SEC-21 | Threat model per module before implementation; mandatory code review; SAST (Semgrep/Bandit) in CI; DAST (OWASP ZAP baseline) against staging before release. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-22 | Verification: OWASP alignment | SEC-22 | Controls verified against OWASP ASVS 5.0 Level 2 (released May 2025) and mapped to the OWASP Top 10:2025 categories (current edition per owasp.org), including A03 Software Supply Chain Failures and A10 Mishandling of Exceptional Conditions; penetration test by an independent party before production go-live. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-23 | Operations: Least privilege infrastructure | SEC-23 | Containers run as non-root with read-only filesystems where possible; database application role limited to DML on application schema; admin access via bastion with MFA. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-24 | Operations: Logging hygiene | SEC-24 | Logs exclude passwords, tokens, card numbers and bank account numbers; personal data masked; log retention 90 days online, 1 year archived (proposed). Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-25 | Web: Customer link security | SEC-25 | Customer progress and estimate approval links use signed, random tokens (≥ 128 bits), expire (default 7 days after delivery), expose only customer-visible data, are rate limited and log IP and time of approvals. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-26 | Privacy: Personal data protection | SEC-26 | Personal data processed only for defined purposes; access restricted; data export and correction supported (FR); applicable rules for every jurisdiction to be confirmed by legal adviser (Appendix M). Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-27 | Multi-tenancy: Tenant support access | SEC-27 | Platform operators cannot access tenant business data without a time-boxed, tenant-approved support grant; all actions under the grant are audited and visible to the tenant. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-28 | Authentication: Staff sign-in | SEC-28 | Require a second factor for every staff session and revoke all tokens on suspension. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-29 | Authorization: Scope | SEC-29 | Deny ungranted endpoint actions and verify district membership on every request. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-30 | Authorization: Decision | SEC-30 | Disallow a submitter or reviewer from authorizing their own revision. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-31 | Data: Legacy credentials | SEC-31 | Exclude the password field from extraction, exception payloads and logs. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-32 | Data: Documents | SEC-32 | Authorize each download before issuing a single-object link valid for at most 15 minutes. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-33 | Data: Encryption | SEC-33 | Encrypt database volumes and object storage. Keep identity encryption keys separate from stored data. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-34 | Audit: Sensitive reads | SEC-34 | Record identity unmasking, print and export with actor, purpose and timestamp. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-35 | Migration: Quarantine | SEC-35 | Restrict unresolved source records to migration staff. Do not execute imported VBA. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-36 | Reporting: CSV safety | SEC-36 | Neutralize formula-leading characters in spreadsheet exports and test with a synthetic trading name. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-37 | Federation: Issuer binding | SEC-37 | Match issuer and subject to one active local identity. Exercise unknown, suspended and unassigned identities before activation. All three must be denied. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-38 | Authorization: Export processing | SEC-38 | Re-evaluate the grant when the export worker starts and again at download. A revoked staff member receives no bytes. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-39 | Authorization: Independent review | SEC-39 | Reject a release when the policy author and ratifier, disclosure preparer and releaser, or recovery operator and verifier are the same person. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-40 | Audit: Regional support | SEC-40 | Require an approved, expiring support case and record every privileged action. End access at expiry even if a session is open. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-41 | Privacy: Recovery artifacts | SEC-41 | Compare all backup and replica locations to the dataset allowlist daily. A mismatch blocks the affected transfer and creates an incident. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |

## Glossary

| Term | Meaning |
|---|---|
| Applicant | The person identified by tbcustomers.cid. |
| Letter | A numbered registry entry identified historically by tbletters.lid. |
| Licence year | Operating period selected for the business. Its label need not equal the issue year. |
| Snapshot | A fixed record of fields used to reproduce an issued document. |

## Other tables (conventions, decisions, appendices)

### 2. Document Control
| Responsibility | Review scope | Approval |
|---|---|---|
| Licensing director | Numbering, eligibility and signature authority | Pending |
| Registry supervisor | Khmer wording, report parity and case handling | Pending |
| Technical lead | Isolation, migration and rollback | Pending |
| Privacy adviser | Permitted fields and retention | Pending |

### 3.1 What changed in this edition
| Reader | Start here | Decision to make |
|---|---|---|
| Licensing director | Sections 6–8 and Appendix M | Approve permitted activities, renewal rules and signature authority. |
| Registrar | Workflows 01, 13 and 14 and Appendix K | Compare each printed language variant with a signed sample. |
| Privacy reviewer | Workflow 15 and report RPT-18 | Authorize data uses, locations, retention and review deadlines. |
| Operations lead | Workflow 16 and report RPT-19 | Select a service tier and approve recovery evidence. |
| Delivery team | Sections 10–19 and Appendix L | Implement scoped transactions and rehearse the migration. |

### 6.3 User classes
| Role code | User class (role) | Characteristics and typical use | Main modules |
|---|---|---|---|
| ADMI | Administrator | Responsible for Staff access | IAM |
| REGI | Registrar | Responsible for Administrative geography, Document production | GEO, APP, LIC, DOC, JUR, LOC |
| INTA | Intake clerk | Responsible for Applicant register, Business premises, Application intake, Annual renewal | GEO, CUS, SIT, APP, LIC, REN, JUR, LOC |
| REVI | Reviewer | Responsible for Case review | CUS, SIT, APP, REV, REN, JUR, LOC |
| APPR | Approver | Responsible for Licence letters, Case review | APP, REV, LIC, REN, JUR, LOC |
| ANAL | Analyst | Responsible for Monthly reporting | GEO, LIC, RPT, JUR, LOC |
| MIGR | Migration lead | Responsible for Access migration | MIG |
| AUDI | Auditor | Responsible for Oversight and retention | REV, LIC, RPT, MIG, AUD, JUR, LOC, GOV, OPS |
| POLI | Policy manager | Publish an authority profile | AUD, JUR |
| LANG | Localization lead | Release a translated certificate | AUD, LOC |
| PRIV | Privacy officer | Handle a personal data request | CUS, AUD, GOV |
| OPER | Operations lead | Recover an authority service | IAM, AUD, OPS |

### 7.0 Requirement Summary by Module
| Module | Mandatory (M) | Optional (O) | Total | FR range |
|---|---|---|---|---|
| M01 Staff access | 10 | 0 | 10 | FR-001 – FR-010 |
| M02 Administrative geography | 10 | 0 | 10 | FR-011 – FR-020 |
| M03 Applicant register | 10 | 0 | 10 | FR-021 – FR-030 |
| M04 Business premises | 10 | 0 | 10 | FR-031 – FR-040 |
| M05 Application intake | 10 | 0 | 10 | FR-041 – FR-050 |
| M06 Case review | 10 | 0 | 10 | FR-051 – FR-060 |
| M07 Licence letters | 10 | 0 | 10 | FR-061 – FR-070 |
| M08 Annual renewal | 10 | 0 | 10 | FR-071 – FR-080 |
| M09 Document production | 10 | 0 | 10 | FR-081 – FR-090 |
| M10 Monthly reporting | 10 | 0 | 10 | FR-091 – FR-100 |
| M11 Access migration | 10 | 0 | 10 | FR-101 – FR-110 |
| M12 Oversight and retention | 10 | 0 | 10 | FR-111 – FR-120 |
| M13 Jurisdiction policies | 10 | 0 | 10 | FR-121 – FR-130 |
| M14 Languages and formats | 10 | 0 | 10 | FR-131 – FR-140 |
| M15 Privacy and data governance | 10 | 0 | 10 | FR-141 – FR-150 |
| M16 Enterprise operations | 10 | 0 | 10 | FR-151 – FR-160 |
| Total | 160 | 0 | 160 |  |

### 9.2 Localization
| ID | Requirement |
|---|---|
| LOC-01 | For Cambodia provide English and Khmer labels, validation messages and print previews. Retain edits across language switches. |
| LOC-02 | Keep Khmer and English personal names separately. Do not generate legal spellings by transliteration. |
| LOC-03 | In the Cambodia profile preserve original Khmer dates alongside canonical dates and require registry confirmation of discrepancies. |
| LOC-04 | If collections are enabled, support profile-approved currencies including USD and KHR in Cambodia using backend decimal arithmetic. |

### 9.3 Two-profile acceptance model
| Setting | Cambodia reference | Synthetic pilot P2 |
|---|---|---|
| Authority and time | BMC, Asia/Phnom_Penh | Separate tenant, Europe/Paris for clock tests |
| Official output | Khmer and English, independent verified names | One test language with a single legal name and a separate right-to-left interface fixture |
| Place hierarchy | Province, district, commune, village | Region, municipality |
| Period reporting | District of the sealed premises | Region at the time of issue |
| Optional collection | USD and KHR if enabled | Disabled |
| Recovery locations | Approved set supplied before activation | Synthetic sites R1-A and R1-B only |

### 10.3.2 Transaction constraints
| Operation | Consistency boundary | Conflict result |
|---|---|---|
| Ratify | Lock authority and class, then test effective interval overlap and author identity. | Keep earlier version unchanged. Return affected version IDs only to authorized reviewers. |
| Reserve | Serialize inside the assigned series. Enforce one issuance per decision and one number per series. | Replay returns the original reference. A different payload on the same key fails. |
| Disclose | Recheck requester, field manifest, grant expiry and consumption in one transaction. | Only the first successful exchange can open the download. |
| Promote | Compare control epoch, regional allowlist and writer lease before transferring ownership. | Losing replica stays read-only. |

### 14.1.1 Interaction and accessibility
| Screen | Normal path | Failure or empty state | Verification |
|---|---|---|---|
| UI-JUR-02 | Compare effective dates and old and new obligations side by side. | Display the conflicting interval and disable ratification. | Tab to each changed obligation and read the old value before the new value. |
| UI-LOC-05 | Preview each language proof at actual print scale. | Show missing glyphs and overflow by page. | Review the longest permitted name in every required script. |
| UI-GOV-03 | Verify the person and preview the disclosure manifest. | Hide the case body until verification is recorded. | Reviewer sees the number and reason for withheld fields without their values. |
| UI-OPS-03 | Compare primary and standby region, lease and checkpoint. | Disable promotion when eligibility is unknown. | A keyboard user can inspect the reason without enabling the action. |

### 15.19 Enterprise failure contracts
| Request | Preconditions | Observable result |
|---|---|---|
| POST /api/v1/policy-versions/{id}/ratify | Different author and reviewer, current row version and evidence reference | 200 with revision and dates. Return 409 POLICY_OVERLAP on a collision. |
| POST /api/v1/letters/{id}/issue | Approved decision, resolved transition rule and valid lease | Return 409 POLICY_REVIEW_REQUIRED if evidence changed or 503 WRITER_UNAVAILABLE when ownership is uncertain. |
| POST /api/v1/service-sites/{id}/promote-site | Approved region, independent authorization and expected epoch | Reject an old epoch with 409 STALE_EPOCH. Reject a disallowed region with 403 REGION_DENIED. |
| POST /api/v1/disclosures/{id}/release-data | Named recipient and approved field manifest | Return a scoped grant and expiry. A consumed link returns 410 on redemption. |

### 16.6 Resource and action restrictions
| Role | Allowed activity | Explicit limit |
|---|---|---|
| Policy manager | Prepare profiles, classes and territorial settings. | Cannot ratify a version. |
| Approver | Ratify a policy or decide a licence after reviewing evidence. | Cannot sign an item they authored, submitted or reviewed. |
| Intake clerk | Bind an eligible case to a policy and record verified name forms. | JUR and LOC create and execute rights apply only to case_policies and name_forms. |
| Localization lead and registrar | Prepare translations and independently sign print proofs respectively. | A proof author cannot sign the same revision. |
| Privacy officer | Review a verified request and prepare the approved subset. | A second assigned officer must authorize disclosure or erasure. |
| Operations lead | Administer provider mappings and recovery runs. | Promotion requires a distinct verifier. No ordinary authority to read case files. |
| Auditor | Inspect scoped event and governance metadata. | Never return identity values, raw disclosures or provider secrets in oversight screens. |

### 17. Data Validation Rules
| Rule | Reject condition | Response |
|---|---|---|
| VR-01 | Birth date after local today | 422 on dob |
| VR-02 | Prior letter cycle or owner mismatch | Stop automatic renewal and request review |
| VR-03 | Unsupported date text in import | Hold raw source value for comparison |
| VR-04 | Missing official language field | Block final preview and identify field |

### 21. Integration Requirements
| ID | Boundary | Recovery |
|---|---|---|
| INT-01 | Read-only Access extraction with field allowlist | Restart by batch digest |
| INT-02 | Private object store for attachments and templates | Compare checksum before release |
| INT-03 | Profile-sized PDF download through authenticated print queue | Retry job with same letter reference |
| INT-04 | Enterprise sign-in with OpenID Connect and authority-specific identity binding | If provider verification fails deny new sessions. Preserve only an incident reference. |
| INT-05 | Staff lifecycle events via an approved SCIM adapter or equivalent directory feed | Record event position and replay from the last accepted sequence. |
| INT-06 | Regional recovery and alert delivery | Retry using the incident ID. Do not send applicant details. |

### 22. Acceptance Criteria
| Gate | Pass condition | Evidence owner |
|---|---|---|
| Legal profile | Exactly one approved version per active class with signed local review. | Licensing director |
| Territory and language | Test cases reach the correct reporting region. Every official variant has a signed, readable proof. | Registrar |
| Data location | All primary, backup and recovery locations appear on the approved manifest. | Privacy officer |
| Isolation | No records, files, cached results or exports cross the two test authorities. | Security reviewer |
| Recovery | Restore inside the approved region, reconcile every series and verify deletion replay. | Operations lead |
| Cutover | Every Access row is loaded or has an approved exception. Validate held cases separately. | Migration lead |

### 23.16 Enterprise operations
| Scenario type | Count |
|---|---|
| Negative | 19 |
| Positive | 55 |
| Concurrency | 3 |
| Calculation | 3 |
| Total | 80 |

### 25. Risks and Mitigation
| Risk | Detection | Owner and mitigation |
|---|---|---|
| RK-01 Silent join loss | Compare letter keys before and after each join | Migration lead holds unmatched keys |
| RK-02 Duplicate number | Concurrent issue rehearsal | Technical lead enforces unique series constraint |
| RK-03 Incorrect Khmer print | Signed side-by-side samples | Registrar blocks unapproved template |
| RK-04 Misclassified renewal | Missing predecessor history | Supervisor requires evidence before linking |
| RK-05 Policy changes during review | Policy version differs at issue | Policy manager pins submission evidence and runs the transition check before issue. |
| RK-06 Foreign-region failover | Standby outside allowlist | Operations lead blocks promotion until the destination is approved. |
| RK-07 Identity-provider outage | Provider unavailable | Suspend new sign-ins and route incident status to affected offices. |
| RK-08 Missing translated legal text | Incomplete proof set | Registrar blocks the affected variant and preserves historical reprints. |

### Appendix A. Docker Compose Deployment Blueprint
| Service | Dependencies | Readiness gate |
|---|---|---|
| proxy | web, api | Certificate loaded |
| web | api | Login page responds |
| api | postgres, redis, minio | Schema version and policy tests pass |
| worker | redis, minio, postgres | Test render and storage check |
| backup | postgres, minio | Verify last restore manifest |

### Appendix F. Optional receipt mapping
| Code | Account | Type | Normal balance | Group | Example | Transaction | Trigger and transaction boundary | Debit | Credit | Balanced | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | Cash | Asset | Dr | No |  |  |  |  |  |  |  |
| 200 | Collections pending allocation | Liability | Cr | No |  |  |  |  |  |  |  |
|  |  |  |  |  | EX-01 | Illustrative USD receipt | Confirmed payment only | 100 Cash 10.00 | 200 Collections pending allocation 10.00 | Yes | No tax assumption. |

### Appendix J. Environment Variable and Configuration Specifications
| Setting | Example | Validation |
|---|---|---|
| TZ | Asia/Phnom_Penh | Cambodia default. Resolve the case zone independently on API and worker |
| DEFAULT_LOCALE | km | Approved language tag for the office |
| DATABASE_URL | Secret reference | Reject privileged runtime role |
| STORAGE_BUCKET | private-licences | Reject anonymous reads |
| COLLECTIONS_ENABLED | false | Requires finance sign-off |
| ACCESS_IMPORT_ENABLED | false | Temporary migration window only |

### Appendix K. Business Document Templates
| Access object | Proposed output and sign-off test |
|---|---|
| rptrequestlicensenew | New application with identity, store and year. No previous reference. |
| rptrequestlicenseold | Renewal request with verified prior number and changed details. |
| rptcertificates and rptcertificates1 | Separate versioned layouts. Compare bilingual names, number, issue dates, premises and signature space with approved proofs. |
| rptreceipts | Confirm whether this acknowledges filing or payment before enabling any financial fields. |
| qrymonthlyreports and qrymonthlyreports1 | Compare district, order, holder and totals with restricted legacy print samples. |
| qrymonthlyreportdistricts and qrymonthlyreportsdistricts1 | Check district selection and page totals independently for each variant. |

### tbprovinces → provinces · 2 rows
| Source column | Destination or handling |
|---|---|
| branchcode | crosswalks → provinces.id |
| province | provinces.name_en |
| provincekh | provinces.name_kh |
| details | Preserve administrative prefix for rendering |

### tbdistricts → districts · 10 rows
| Source column | Destination or handling |
|---|---|
| did | crosswalks → districts.id |
| district | districts.name_en |
| districtkh | districts.name_kh |
| details | Preserve administrative prefix for rendering |
| branchcode | Resolve parent province by source key |
| detailen | Preserve administrative prefix for rendering |

### tbcommunes → communes · 68 rows
| Source column | Destination or handling |
|---|---|
| cid | crosswalks → communes.id |
| commune | communes.name_en |
| communekh | communes.name_kh |
| details | Preserve administrative prefix for rendering |
| did | Resolve parent district by source key |

### tbvillages → villages · 616 rows
| Source column | Destination or handling |
|---|---|
| vid | crosswalks → villages.id |
| village | villages.name_en |
| villagekh | villages.name_kh |
| cid | Resolve parent commune by source key |
| details | Preserve administrative prefix for rendering |

### tbcustomers → customers · 117 rows
| Source column | Destination or handling |
|---|---|
| cid | crosswalks → customers.id |
| nid | identities encrypted value and restricted match key |
| lastnamekh | customers.family_kh |
| firstnamekh | customers.given_kh |
| lastnameen | customers.family_en |
| firstnameen | customers.given_en |
| gender | customers.gender |
| dob | customers.dob |
| bvillage | Verify birth path at village level |
| bcommune | Verify birth path at commune level |
| bdistrict | Verify birth path at district level |
| bprovince | Verify birth path at province level |
| cvillage | Verify current path at village level |
| ccommune | Verify current path at commune level |
| cdistrict | Verify current path at district level |
| cprovince | Verify current path at province level |
| phonenumber | customers.phone |
| nationality | customers.nationality |
| Ethnicity | Exclude from live profiles pending privacy approval |
| chomeno | addresses.house_no |
| cstreetno | addresses.street_no |
| cgroupno | addresses.group_no |
| description | Restricted legacy note pending review |

### tbletters → letters · 114 rows
| Source column | Destination or handling |
|---|---|
| lid | crosswalks → letters.id |
| cid | Resolve parent customer by source key |
| letterno | letters.letter_no as text |
| dateen | letters.date_en and validated issue date |
| datekh | letters.date_kh verbatim |
| status | letters.source_status without approval inference |
| companyname | companies.trading_name and sealed print payload |
| storenoen | letter_snapshots.payload_json · storenoen (preserve raw value and resolve any location key separately) |
| villagekh | letter_snapshots.payload_json · villagekh (preserve raw value and resolve any location key separately) |
| communekh | letter_snapshots.payload_json · communekh (preserve raw value and resolve any location key separately) |
| districtkh | letter_snapshots.payload_json · districtkh (preserve raw value and resolve any location key separately) |
| provincekh | letter_snapshots.payload_json · provincekh (preserve raw value and resolve any location key separately) |
| villageen | letter_snapshots.payload_json · villageen (preserve raw value and resolve any location key separately) |
| communeen | letter_snapshots.payload_json · communeen (preserve raw value and resolve any location key separately) |
| districten | letter_snapshots.payload_json · districten (preserve raw value and resolve any location key separately) |
| provinceen | letter_snapshots.payload_json · provinceen (preserve raw value and resolve any location key separately) |
| descriptionen | letter_snapshots.payload_json · descriptionen (preserve raw value and resolve any location key separately) |
| licenceyear | Resolve operation_years by label |
| storenokh | letter_snapshots.payload_json · storenokh (preserve raw value and resolve any location key separately) |
| descriptionkh | letter_snapshots.payload_json · descriptionkh (preserve raw value and resolve any location key separately) |
| oldletterno | renewals.old_letter_no after verified match |

### tboperationyear → operation_years · 1 rows
| Source column | Destination or handling |
|---|---|
| id | crosswalks → operation_years.id |
| operationyear | operation_years.year_value |
| description | Restricted legacy note pending review |

### tbusers → users · 5 rows
| Source column | Destination or handling |
|---|---|
| uid | crosswalks → users.id |
| username | users.login_name after uniqueness check |
| usernameen | Restricted legacy profile metadata pending validation |
| password | Exclude before staging. Require fresh enrolment. |
| lastname | Restricted legacy profile metadata pending validation |
| firstname | Restricted legacy profile metadata pending validation |
| gender | users.gender |
| position | users.position |
| division | users.division |
| phonenumber | users.phone |

### Appendix M. Outstanding Stakeholder Decisions and Assumptions
| Decision | Proposed default and question | Owner |
|---|---|---|
| OD-01 | Treat 0 as a legacy reporting filter only. Which values mean issued, void or expired? | Registry supervisor |
| OD-02 | Lock a series per office and year. Confirm prefix, reset, gaps and starting value. | Licensing director |
| OD-03 | Require independent authorization. Confirm reviewer roles and permitted exceptions. | Licensing director |
| OD-04 | Verify predecessor manually when missing. Confirm renewal window and eligibility after relocation. | Registry supervisor |
| OD-05 | Keep collections disabled. Confirm receipt purpose, fees, currency and any applicable tax with advisers. No VAT rate is assumed. | Finance adviser |
| OD-06 | Minimize identity fields. Confirm lawful purpose, report masking and retention before import. | Privacy adviser |
| OD-07 | Compare every print variant. Confirm Khmer dates, address prefixes, signature and paper dimensions. | Registrar |
| OD-08 | Use issue month in Phnom Penh time. Confirm report cutoff, historical age convention and void handling. | Reporting lead |
| OD-09 | ICT BMC, Cambodia, English and Khmer, optional USD and KHR. Confirm office name, branding and production hosting. | Sponsor |
| OD-10 | Use Next.js, FastAPI, PostgreSQL RLS, Redis and private object storage in Docker Compose with JWT and RBAC. Confirm cloud or on-premises deployment and load targets. | Technical lead |
| OD-11 | Identify each destination jurisdiction, local adviser, authority and required evidence for activating a licence class. | Sponsor |
| OD-12 | Confirm validity periods, renewal boundaries, holidays and transitional treatment for pending cases. | Licensing director |
| OD-13 | Approve official scripts, calendar, numbering and proof set. Pilot formats are illustrative. | Registrar |
| OD-14 | Confirm collection purposes, retention triggers, request deadlines, notification rules and permitted locations including support access. | Local privacy adviser |
| OD-15 | Select enterprise identity provider, role owners, second-factor policy and suspension propagation target. | Security lead |
| OD-16 | Approve service tier, outage measurement, permitted standby regions and recovery drill budget. | Operations lead |
| OD-17 | Determine whether legacy receipt functions acknowledge filings or record payments. Keep collections disabled until approved. | Finance lead |

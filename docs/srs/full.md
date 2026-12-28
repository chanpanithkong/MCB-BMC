
# Money Changer Business Licensing System


## Software Requirements Specification · Enterprise and Global Edition

**Draft v2.0** · ICTBMC-MBL-SRS-2026-002 · 28 December 2026

ICT BMC · Enterprise Software Engineering Division · Cambodia

Cambodia is the default profile. Each additional jurisdiction requires approval of its licensing rules, document templates, personal data handling and hosting locations.

[New modules](#section-7) · [Workflows](#section-13) · [Release criteria](#section-22) · [Outstanding decisions](#section-appendix-m)

<a id="section-2"></a>


# 2. Document Control

ICT BMC · Enterprise Software Engineering Division, Cambodia. Version 2.0 defines a configurable licensing platform. This draft records the proposed replacement for MoneyChangerBusiness 28122026.accdb. Distribute the specification independently of the restricted source file.


| Responsibility | Review scope | Approval |
|---|---|---|
| Licensing director | Numbering, eligibility and signature authority | Pending |
| Registry supervisor | Khmer wording, report parity and case handling | Pending |
| Technical lead | Isolation, migration and rollback | Pending |
| Privacy adviser | Permitted fields and retention | Pending |

<a id="section-3"></a>


# 3. Revision History


| Version | Date | Change | Status |
|---|---|---|---|
| 1.0 | 28 December 2026 | First draft from Access metadata, saved queries and aggregate counts | Pending review |
| 2.0 | 28 December 2026 | Global profiles, privacy operations, identity integration and recovery gates. FR-001 through FR-120 retained. | Pending review |


### 3.1 What changed in this edition

The original Access register establishes the Cambodia baseline. Global scope is a design proposal. The four additional modules cover jurisdiction rules, language and currency settings, privacy controls and enterprise operation. The baseline source file was neither modified nor migrated.


| Reader | Start here | Decision to make |
|---|---|---|
| Licensing director | Sections 6–8 and Appendix M | Approve permitted activities, renewal rules and signature authority. |
| Registrar | Workflows 01, 13 and 14 and Appendix K | Compare each printed language variant with a signed sample. |
| Privacy reviewer | Workflow 15 and report RPT-18 | Authorize data uses, locations, retention and review deadlines. |
| Operations lead | Workflow 16 and report RPT-19 | Select a service tier and approve recovery evidence. |
| Delivery team | Sections 10–19 and Appendix L | Implement scoped transactions and rehearse the migration. |


# 4. Table of Contents

- [2. Document Control](#section-2)

- [3. Revision History](#section-3)

- [5. Introduction](#section-5)

- [6. Overall Description](#section-6)

- [7. Functional Requirements](#section-7)

- [8. Business Rules](#section-8)

- [9. Non-Functional Requirements](#section-9)

- [10. Database Design](#section-10)

- [11. Entity Relationship Diagram (ERD)](#section-11)

- [12. System Architecture](#section-12)

- [13. System Workflows](#section-13)

- [14. User Interface Requirements](#section-14)

- [15. API Specifications](#section-15)

- [16. Role and Permission Matrix](#section-16)

- [17. Data Validation Rules](#section-17)

- [18. Error Handling](#section-18)

- [19. Security Requirements](#section-19)

- [20. Reporting Requirements](#section-20)

- [21. Integration Requirements](#section-21)

- [22. Acceptance Criteria](#section-22)

- [23. Test Scenarios (Given-When-Then)](#section-23)

- [24. Project Scope and Implementation Phases](#section-24)

- [25. Risks and Mitigation](#section-25)

- [26. Appendices](#section-26)

- [Appendix A. Docker Compose Deployment Blueprint](#section-appendix-a)

- [Appendix B. Requirements Traceability Matrix](#section-appendix-b)

- [Appendix C. Database Data Dictionary Catalogue](#section-appendix-c)

- [Appendix D. API Endpoint Inventory](#section-appendix-d)

- [Appendix E. UI Screen Inventory and Navigation Map](#section-appendix-e)

- [Appendix F. Optional receipt mapping](#section-appendix-f)

- [Appendix G. Document Numbering Conventions](#section-appendix-g)

- [Appendix H. Business Document Status Transitions](#section-appendix-h)

- [Appendix I. Sample Business Data and Transaction Scenarios](#section-appendix-i)

- [Appendix J. Environment Variable and Configuration Specifications](#section-appendix-j)

- [Appendix K. Business Document Templates](#section-appendix-k)

- [Appendix L. Data Migration and Reconciliation Plan](#section-appendix-l)

- [Appendix M. Outstanding Stakeholder Decisions and Assumptions](#section-appendix-m)

- [Appendix N. Requirements Coverage Summary and Quality Control Report](#section-appendix-n)

- [Appendix O. Mermaid Diagram Source](#section-appendix-o)

<a id="section-5"></a>


# 5. Introduction


### 5.1 Purpose

Give counter staff, decision makers and implementers a common testable definition of a money changer licence case. A reviewer should be able to trace any printed letter to its holder, premises, operating year and decision.


### 5.2 Scope

Replace the desktop register with a staff web application. Retain Khmer and English information, new requests, prior-letter references, certificates, receipts and district reporting. Currency trades, rate boards, customer balances and public self-service are outside this release.


### 5.3 Definitions


| Term | Meaning |
|---|---|
| Applicant | The person identified by tbcustomers.cid. |
| Letter | A numbered registry entry identified historically by tbletters.lid. |
| Licence year | Operating period selected for the business. Its label need not equal the issue year. |
| Snapshot | A fixed record of fields used to reproduce an issued document. |


### 5.4 References

The source baseline comprises eight Access tables, the names of ten forms and nine reports, and the saved queries described in Appendix L. ISO/IEC/IEEE 29148 informs the requirements structure. No policy approval or certification is implied.

<a id="section-6"></a>


# 6. Overall Description


### 6.1 Product perspective

An applicant can operate several premises. Staff must identify the correct premises before creating a renewal. A letter records the location as issued even if the holder later changes residence. The proposed web workflow adds review, immutable copies, district access controls and migration quarantine. These controls require client validation.

**Interpreting the global edition**

An authority is the licensing organization and the tenant boundary. It may operate offices in several jurisdictions. A jurisdiction selects the policy, civil calendar, languages, data locations and territorial hierarchy that apply to a case. Changing the interface language never changes the applicable rules.

Cambodia is the reference configuration for inherited examples. References to Khmer and English, four administrative levels, district reports and A4 layouts apply to that profile. In another approved profile use its official languages, reporting level and signed paper layout. The system must retain the historical interpretation of existing letters. A synthetic pilot profile tests portability without asserting authorization in another country.

![System context of the Money Changer Business Licensing System](MBL_figures_v2/context.png)

*Figure 1. System context of the Money Changer Business Licensing System*


### 6.2 Product Functions Summary

The MBL consists of 16 modules. The dependency column lists modules whose services or data the module requires; the phase column refers to Section 24.


| Module ID | Module Name | Required Capabilities | Depends on | Phase | Type | FRs |
|---|---|---|---|---|---|---|
| M01 | Staff access | tenants, users, roles, grants, sessions | None | 1 | Core | 10 |
| M02 | Administrative geography | provinces, districts, communes, villages, geo changes | IAM | 1 | Core | 10 |
| M03 | Applicant register | customers, identities, addresses, aliases, duplicate cases | GEO | 2 | Core | 10 |
| M04 | Business premises | companies, stores, site addresses, site changes, site checks | CUS | 2 | Core | 10 |
| M05 | Application intake | operation years, applications, requirements, evidence, submissions | SIT | 2 | Core | 10 |
| M06 | Case review | assignments, findings, corrections, recommendations, decisions | APP | 3 | Core | 10 |
| M07 | Licence letters | number series, letters, letter snapshots, voids, replacements | REV | 3 | Core | 10 |
| M08 | Annual renewal | renewals, eligibility, year links, renewal diffs, successions | LIC | 3 | Core | 10 |
| M09 | Document production | templates, certificates, receipts, print jobs, reprints | LIC | 4 | Core | 10 |
| M10 | Monthly reporting | periods, district totals, monthly rows, report runs, exports | LIC | 4 | Core | 10 |
| M11 | Access migration | batches, source rows, crosswalks, exceptions, reconciliations | IAM, GEO | 1 | Core | 10 |
| M12 | Oversight and retention | events, access reviews, holds, retention rules, disposals | IAM | 1 | Core | 10 |
| M13 | Jurisdiction policies | jurisdictions policy versions licence classes territories case policies | IAM, AUD | 1 | Core | 10 |
| M14 | Languages and formats | locale packs name forms format profiles currency rules template reviews | JUR, IAM | 1 | Core | 10 |
| M15 | Privacy and data governance | data policies residency rules privacy cases disclosures erasure jobs | JUR, IAM | 1 | Core | 10 |
| M16 | Enterprise operations | identity providers provisioning events service sites recovery runs incident records | JUR, IAM | 1 | Core | 10 |

![Module dependency map](MBL_figures_v2/modules.png)

*Figure 2. Module dependency map*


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


### 6.4 Environment

Office browsers use HTTPS and a profile-sized print service (A4 by default). All business cutoffs use the authority time zone, initially Asia/Phnom_Penh. Store timestamps in UTC and civil dates separately.


### 6.5 Constraints

Treat the source as read-only. Do not infer entitlement from a historical status code. Preserve original date and number strings when parsing fails.


### 6.6 Assumptions

A staff member acts on behalf of each applicant. The authority supplies approved forms and decides who may sign. No Access macro was executed and no printed form has been certified for parity.

<a id="section-7"></a>


# 7. Functional Requirements

Mandatory requirements describe the target release. Access behavior is identified separately in Appendix L. Every operation is limited to the authenticated authority except sign-in, refresh and installation provisioning.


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


### 7.1 M01 Staff access

*Capabilities:* tenants, users, roles, grants, sessions. *Depends on:* None.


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


### 7.2 M02 Administrative geography

*Capabilities:* provinces, districts, communes, villages, geo changes. *Depends on:* IAM.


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


### 7.3 M03 Applicant register

*Capabilities:* customers, identities, addresses, aliases, duplicate cases. *Depends on:* GEO.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-021 | M | Check customers | The system shall flag a future birth date without imposing an age threshold. **Acceptance:** AC-021 (Section 22). **Trace:** Rules: BR-CUS-01; Tables: customers; API: API-CUS-005; UI: UI-CUS-01 |
| FR-022 | M | Inspect customers | The system shall let the intake clerk locate customers by record reference and inspect tenants, family kh, given kh, family en, given en, dob, gender, nationality, phone within the authorized scope. **Acceptance:** AC-022 (Section 22). **Trace:** Tables: customers; API: API-CUS-001, API-CUS-003; UI: UI-CUS-01 |
| FR-023 | M | Match identities | The system shall compare normalized identity keys within the authority without exposing full numbers. **Acceptance:** AC-023 (Section 22). **Trace:** Rules: BR-CUS-02; Tables: identities; API: API-CUS-010; UI: UI-CUS-02 |
| FR-024 | M | Inspect identities | The system shall let the intake clerk locate identities by record reference and inspect customers, nid ciphertext, nid match key within the authorized scope. **Acceptance:** AC-024 (Section 22). **Trace:** Tables: identities; API: API-CUS-006, API-CUS-008; UI: UI-CUS-02 |
| FR-025 | M | Confirm addresses | The system shall maintain birth and current residence as independent paths. **Acceptance:** AC-025 (Section 22). **Trace:** Rules: BR-CUS-03; Tables: addresses; API: API-CUS-015; UI: UI-CUS-03 |
| FR-026 | M | Inspect addresses | The system shall let the intake clerk locate addresses by record reference and inspect customers, villages, address kind, house no, street no, group no within the authorized scope. **Acceptance:** AC-026 (Section 22). **Trace:** Tables: addresses; API: API-CUS-011, API-CUS-013; UI: UI-CUS-03 |
| FR-027 | M | Index aliases | The system shall find alternate English spellings without replacing Khmer legal names. **Acceptance:** AC-027 (Section 22). **Trace:** Tables: aliases; API: API-CUS-020; UI: UI-CUS-04 |
| FR-028 | M | Inspect aliases | The system shall let the intake clerk locate aliases by record reference and inspect customers, spelling, locale within the authorized scope. **Acceptance:** AC-028 (Section 22). **Trace:** Tables: aliases; API: API-CUS-016, API-CUS-018; UI: UI-CUS-04 |
| FR-029 | M | Resolve duplicate cases | The system shall require a recorded decision before linking suspected duplicates. **Acceptance:** AC-029 (Section 22). **Trace:** Tables: duplicate_cases; API: API-CUS-025; UI: UI-CUS-05 |
| FR-030 | M | Inspect duplicate cases | The system shall let the intake clerk locate duplicate cases by record reference and inspect customers, other ref, reason within the authorized scope. **Acceptance:** AC-030 (Section 22). **Trace:** Tables: duplicate_cases; API: API-CUS-021, API-CUS-023; UI: UI-CUS-05 |


### 7.4 M04 Business premises

*Capabilities:* companies, stores, site addresses, site changes, site checks. *Depends on:* CUS.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-031 | M | Verify companies | The system shall preserve the exact business name used on the application. **Acceptance:** AC-031 (Section 22). **Trace:** Rules: BR-SIT-01; Tables: companies; API: API-SIT-005; UI: UI-SIT-01 |
| FR-032 | M | Inspect companies | The system shall let the intake clerk locate companies by record reference and inspect customers, trading name within the authorized scope. **Acceptance:** AC-032 (Section 22). **Trace:** Tables: companies; API: API-SIT-001, API-SIT-003; UI: UI-SIT-01 |
| FR-033 | M | Check stores | The system shall retain separate Khmer and English stall numbers. **Acceptance:** AC-033 (Section 22). **Trace:** Rules: BR-SIT-02; Tables: stores; API: API-SIT-010; UI: UI-SIT-02 |
| FR-034 | M | Inspect stores | The system shall let the intake clerk locate stores by record reference and inspect companies, villages, store no en, store no kh within the authorized scope. **Acceptance:** AC-034 (Section 22). **Trace:** Tables: stores; API: API-SIT-006, API-SIT-008; UI: UI-SIT-02 |
| FR-035 | M | Confirm site addresses | The system shall block certification when either required address rendering is absent. **Acceptance:** AC-035 (Section 22). **Trace:** Rules: BR-SIT-03; Tables: site_addresses; API: API-SIT-015; UI: UI-SIT-03 |
| FR-036 | M | Inspect site addresses | The system shall let the intake clerk locate site addresses by record reference and inspect stores, line en, line kh within the authorized scope. **Acceptance:** AC-036 (Section 22). **Trace:** Tables: site_addresses; API: API-SIT-011, API-SIT-013; UI: UI-SIT-03 |
| FR-037 | M | Apply site changes | The system shall version relocation independently from the owner’s residence. **Acceptance:** AC-037 (Section 22). **Trace:** Tables: site_changes; API: API-SIT-020; UI: UI-SIT-04 |
| FR-038 | M | Inspect site changes | The system shall let the intake clerk locate site changes by record reference and inspect stores, effective on, reason within the authorized scope. **Acceptance:** AC-038 (Section 22). **Trace:** Tables: site_changes; API: API-SIT-016, API-SIT-018; UI: UI-SIT-04 |
| FR-039 | M | Complete site checks | The system shall record premises findings against the inspected location version. **Acceptance:** AC-039 (Section 22). **Trace:** Tables: site_checks; API: API-SIT-025; UI: UI-SIT-05 |
| FR-040 | M | Inspect site checks | The system shall let the intake clerk locate site checks by record reference and inspect stores, outcome, checked on within the authorized scope. **Acceptance:** AC-040 (Section 22). **Trace:** Tables: site_checks; API: API-SIT-021, API-SIT-023; UI: UI-SIT-05 |


### 7.5 M05 Application intake

*Capabilities:* operation years, applications, requirements, evidence, submissions. *Depends on:* SIT.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-041 | M | Open operation years | The system shall reject overlapping submission windows for the same licence year. **Acceptance:** AC-041 (Section 22). **Trace:** Rules: BR-APP-01; Tables: operation_years; API: API-APP-005; UI: UI-APP-01 |
| FR-042 | M | Inspect operation years | The system shall let the intake clerk locate operation years by record reference and inspect tenants, year value, opens on, closes on within the authorized scope. **Acceptance:** AC-042 (Section 22). **Trace:** Tables: operation_years; API: API-APP-001, API-APP-003; UI: UI-APP-01 |
| FR-043 | M | Submit applications | The system shall require an open year and a store belonging to the applicant. **Acceptance:** AC-043 (Section 22). **Trace:** Rules: BR-APP-02; Tables: applications; API: API-APP-010; UI: UI-APP-02 |
| FR-044 | M | Inspect applications | The system shall let the intake clerk locate applications by record reference and inspect customers, stores, operation years, request kind, submitted at within the authorized scope. **Acceptance:** AC-044 (Section 22). **Trace:** Tables: applications; API: API-APP-006, API-APP-008; UI: UI-APP-02 |
| FR-045 | M | Publish requirements | The system shall version separate new and renewal checklists. **Acceptance:** AC-045 (Section 22). **Trace:** Rules: BR-APP-03; Tables: requirements; API: API-APP-015; UI: UI-APP-03 |
| FR-046 | M | Inspect requirements | The system shall let the intake clerk locate requirements by record reference and inspect operation years, request kind, item code within the authorized scope. **Acceptance:** AC-046 (Section 22). **Trace:** Tables: requirements; API: API-APP-011, API-APP-013; UI: UI-APP-03 |
| FR-047 | M | Accept evidence | The system shall bind a clean attachment to exactly one checklist position. **Acceptance:** AC-047 (Section 22). **Trace:** Tables: evidence; API: API-APP-020; UI: UI-APP-04 |
| FR-048 | M | Inspect evidence | The system shall let the intake clerk locate evidence by record reference and inspect applications, requirements, object key, digest within the authorized scope. **Acceptance:** AC-048 (Section 22). **Trace:** Tables: evidence; API: API-APP-016, API-APP-018; UI: UI-APP-04 |
| FR-049 | M | Freeze submissions | The system shall capture the submitted revision and prevent subsequent edits to it. **Acceptance:** AC-049 (Section 22). **Trace:** Tables: submissions; API: API-APP-024; UI: UI-APP-05 |
| FR-050 | M | Inspect submissions | The system shall let the intake clerk locate submissions by record reference and inspect applications, revision no, submitted by within the authorized scope. **Acceptance:** AC-050 (Section 22). **Trace:** Tables: submissions; API: API-APP-021, API-APP-023; UI: UI-APP-05 |


### 7.6 M06 Case review

*Capabilities:* assignments, findings, corrections, recommendations, decisions. *Depends on:* APP.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-051 | M | Claim assignments | The system shall allow only one active reviewer for a revision. **Acceptance:** AC-051 (Section 22). **Trace:** Rules: BR-REV-01; Tables: assignments; API: API-REV-005; UI: UI-REV-01 |
| FR-052 | M | Inspect assignments | The system shall let the reviewer locate assignments by record reference and inspect submissions, users, due on within the authorized scope. **Acceptance:** AC-052 (Section 22). **Trace:** Tables: assignments; API: API-REV-001, API-REV-003; UI: UI-REV-01 |
| FR-053 | M | Raise findings | The system shall block recommendation while any mandatory defect is open. **Acceptance:** AC-053 (Section 22). **Trace:** Rules: BR-REV-02; Tables: findings; API: API-REV-010; UI: UI-REV-02 |
| FR-054 | M | Inspect findings | The system shall let the reviewer locate findings by record reference and inspect assignments, item code, severity, note within the authorized scope. **Acceptance:** AC-054 (Section 22). **Trace:** Tables: findings; API: API-REV-006, API-REV-008; UI: UI-REV-02 |
| FR-055 | M | Close corrections | The system shall require a response and a reviewer confirmation for each defect. **Acceptance:** AC-055 (Section 22). **Trace:** Rules: BR-REV-03; Tables: corrections; API: API-REV-015; UI: UI-REV-03 |
| FR-056 | M | Inspect corrections | The system shall let the reviewer locate corrections by record reference and inspect findings, response, resolved at within the authorized scope. **Acceptance:** AC-056 (Section 22). **Trace:** Tables: corrections; API: API-REV-011, API-REV-013; UI: UI-REV-03 |
| FR-057 | M | Forward recommendations | The system shall bind the recommendation to the exact examined revision. **Acceptance:** AC-057 (Section 22). **Trace:** Tables: recommendations; API: API-REV-020; UI: UI-REV-04 |
| FR-058 | M | Inspect recommendations | The system shall let the reviewer locate recommendations by record reference and inspect assignments, outcome, rationale within the authorized scope. **Acceptance:** AC-058 (Section 22). **Trace:** Tables: recommendations; API: API-REV-016, API-REV-018; UI: UI-REV-04 |
| FR-059 | M | Authorize decisions | The system shall require an independent approver and a reason for refusal. **Acceptance:** AC-059 (Section 22). **Trace:** Tables: decisions; API: API-REV-024; UI: UI-REV-05 |
| FR-060 | M | Inspect decisions | The system shall let the reviewer locate decisions by record reference and inspect recommendations, users, outcome, reason, decided at within the authorized scope. **Acceptance:** AC-060 (Section 22). **Trace:** Tables: decisions; API: API-REV-021, API-REV-023; UI: UI-REV-05 |


### 7.7 M07 Licence letters

*Capabilities:* number series, letters, letter snapshots, voids, replacements. *Depends on:* REV.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-061 | M | Reserve number series | The system shall allocate numbers atomically within the approved series. **Acceptance:** AC-061 (Section 22). **Trace:** Rules: BR-LIC-01; Tables: number_series; API: API-LIC-005; UI: UI-LIC-01 |
| FR-062 | M | Inspect number series | The system shall let the approver locate number series by record reference and inspect operation years, prefix, last value within the authorized scope. **Acceptance:** AC-062 (Section 22). **Trace:** Tables: number_series; API: API-LIC-001, API-LIC-003; UI: UI-LIC-01 |
| FR-063 | M | Issue letters | The system shall issue once per approved decision and retain the original letter number on retry. **Acceptance:** AC-063 (Section 22). **Trace:** Rules: BR-LIC-02; Tables: letters; API: API-LIC-010; UI: UI-LIC-02 |
| FR-064 | M | Inspect letters | The system shall let the approver locate letters by record reference and inspect decisions, customers, stores, operation years, letter no, date en, date kh, source status, description en, description kh within the authorized scope. **Acceptance:** AC-064 (Section 22). **Trace:** Tables: letters; API: API-LIC-006, API-LIC-008; UI: UI-LIC-02 |
| FR-065 | M | Seal letter snapshots | The system shall freeze names, premises, dates and both descriptions together. **Acceptance:** AC-065 (Section 22). **Trace:** Rules: BR-LIC-03; Tables: letter_snapshots; API: API-LIC-014; UI: UI-LIC-03 |
| FR-066 | M | Inspect letter snapshots | The system shall let the approver locate letter snapshots by record reference and inspect letters, payload json, digest within the authorized scope. **Acceptance:** AC-066 (Section 22). **Trace:** Tables: letter_snapshots; API: API-LIC-011, API-LIC-013; UI: UI-LIC-03 |
| FR-067 | M | Confirm voids | The system shall retain a cancelled number with its explanation and prohibit reuse. **Acceptance:** AC-067 (Section 22). **Trace:** Tables: voids; API: API-LIC-019; UI: UI-LIC-04 |
| FR-068 | M | Inspect voids | The system shall let the approver locate voids by record reference and inspect letters, reason, authorized by within the authorized scope. **Acceptance:** AC-068 (Section 22). **Trace:** Tables: voids; API: API-LIC-015, API-LIC-017; UI: UI-LIC-04 |
| FR-069 | M | Link replacements | The system shall retain both letters when correcting a printed certificate. **Acceptance:** AC-069 (Section 22). **Trace:** Tables: replacements; API: API-LIC-024; UI: UI-LIC-05 |
| FR-070 | M | Inspect replacements | The system shall let the approver locate replacements by record reference and inspect letters, successor ref, reason within the authorized scope. **Acceptance:** AC-070 (Section 22). **Trace:** Tables: replacements; API: API-LIC-020, API-LIC-022; UI: UI-LIC-05 |


### 7.8 M08 Annual renewal

*Capabilities:* renewals, eligibility, year links, renewal diffs, successions. *Depends on:* LIC.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-071 | M | Link renewals | The system shall resolve the prior number to a single verified predecessor. **Acceptance:** AC-071 (Section 22). **Trace:** Rules: BR-REN-01; Tables: renewals; API: API-REN-005; UI: UI-REN-01 |
| FR-072 | M | Inspect renewals | The system shall let the intake clerk locate renewals by record reference and inspect applications, letters, old letter no within the authorized scope. **Acceptance:** AC-072 (Section 22). **Trace:** Tables: renewals; API: API-REN-001, API-REN-003; UI: UI-REN-01 |
| FR-073 | M | Check eligibility | The system shall compare predecessor owner and store before renewal. **Acceptance:** AC-073 (Section 22). **Trace:** Rules: BR-REN-02; Tables: eligibility; API: API-REN-010; UI: UI-REN-02 |
| FR-074 | M | Inspect eligibility | The system shall let the intake clerk locate eligibility by record reference and inspect renewals, result, checked at within the authorized scope. **Acceptance:** AC-074 (Section 22). **Trace:** Tables: eligibility; API: API-REN-006, API-REN-008; UI: UI-REN-02 |
| FR-075 | M | Validate year links | The system shall require the target year to follow the predecessor year chronologically. **Acceptance:** AC-075 (Section 22). **Trace:** Rules: BR-REN-03; Tables: year_links; API: API-REN-015; UI: UI-REN-03 |
| FR-076 | M | Inspect year links | The system shall let the intake clerk locate year links by record reference and inspect renewals, operation years, previous year within the authorized scope. **Acceptance:** AC-076 (Section 22). **Trace:** Tables: year_links; API: API-REN-011, API-REN-013; UI: UI-REN-03 |
| FR-077 | M | Acknowledge renewal diffs | The system shall highlight every changed bilingual premises field before submission. **Acceptance:** AC-077 (Section 22). **Trace:** Tables: renewal_diffs; API: API-REN-020; UI: UI-REN-04 |
| FR-078 | M | Inspect renewal diffs | The system shall let the intake clerk locate renewal diffs by record reference and inspect renewals, field name, prior value, proposed value within the authorized scope. **Acceptance:** AC-078 (Section 22). **Trace:** Tables: renewal_diffs; API: API-REN-016, API-REN-018; UI: UI-REN-04 |
| FR-079 | M | Complete successions | The system shall preserve prior coverage until the successor is issued. **Acceptance:** AC-079 (Section 22). **Trace:** Tables: successions; API: API-REN-025; UI: UI-REN-05 |
| FR-080 | M | Inspect successions | The system shall let the intake clerk locate successions by record reference and inspect renewals, letters, effective on within the authorized scope. **Acceptance:** AC-080 (Section 22). **Trace:** Tables: successions; API: API-REN-021, API-REN-023; UI: UI-REN-05 |


### 7.9 M09 Document production

*Capabilities:* templates, certificates, receipts, print jobs, reprints. *Depends on:* LIC.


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


### 7.10 M10 Monthly reporting

*Capabilities:* periods, district totals, monthly rows, report runs, exports. *Depends on:* LIC.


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


### 7.11 M11 Access migration

*Capabilities:* batches, source rows, crosswalks, exceptions, reconciliations. *Depends on:* IAM, GEO.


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


### 7.12 M12 Oversight and retention

*Capabilities:* events, access reviews, holds, retention rules, disposals. *Depends on:* IAM.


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


### 7.13 M13 Jurisdiction policies

*Capabilities:* jurisdictions policy versions licence classes territories case policies. *Depends on:* IAM, AUD.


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


### 7.14 M14 Languages and formats

*Capabilities:* locale packs name forms format profiles currency rules template reviews. *Depends on:* JUR, IAM.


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


### 7.15 M15 Privacy and data governance

*Capabilities:* data policies residency rules privacy cases disclosures erasure jobs. *Depends on:* JUR, IAM.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-141 | M | Data policies | The system shall associate each collected field with an approved purpose, role scope and retention trigger. **Acceptance:** AC-141 (Section 22). **Trace:** Rules: BR-GOV-01; Tables: data_policies; API: API-GOV-005, API-GOV-003; UI: UI-GOV-01 |
| FR-142 | M | Data policies · Scope | The system shall block collection if a required field lacks an approved processing basis. **Acceptance:** AC-142 (Section 22). **Trace:** Rules: BR-GOV-01; Tables: data_policies; API: API-GOV-005, API-GOV-003; UI: UI-GOV-01 |
| FR-143 | M | Residency rules | The system shall apply approved location restrictions to primary storage, object copies, logs, queues and backups. **Acceptance:** AC-143 (Section 22). **Trace:** Rules: BR-GOV-02; Tables: residency_rules; API: API-GOV-010, API-GOV-008; UI: UI-GOV-02 |
| FR-144 | M | Residency rules · Continuity | The system shall reject failover to an unapproved region even during an outage. **Acceptance:** AC-144 (Section 22). **Trace:** Rules: BR-GOV-02; Tables: residency_rules; API: API-GOV-010, API-GOV-008; UI: UI-GOV-02 |
| FR-145 | M | Privacy cases | The system shall verify the requester and compute the review deadline using the approved local calendar. **Acceptance:** AC-145 (Section 22). **Trace:** Tables: privacy_cases; API: API-GOV-015, API-GOV-013; UI: UI-GOV-03 |
| FR-146 | M | Privacy cases · Policy check | The system shall preserve issued documents when a person requests correction of a spelling. **Acceptance:** AC-146 (Section 22). **Trace:** Tables: privacy_cases; API: API-GOV-015, API-GOV-013; UI: UI-GOV-03 |
| FR-147 | M | Disclosures | The system shall release only fields approved for the verified recipient through a short-lived grant. **Acceptance:** AC-147 (Section 22). **Trace:** Tables: disclosures; API: API-GOV-019, API-GOV-018; UI: UI-GOV-04 |
| FR-148 | M | Disclosures · Validation | The system shall prevent reuse of a consumed personal-data download link. **Acceptance:** AC-148 (Section 22). **Trace:** Tables: disclosures; API: API-GOV-019, API-GOV-018; UI: UI-GOV-04 |
| FR-149 | M | Erasure jobs | The system shall recheck the retention trigger and active holds immediately before deleting eligible personal data. **Acceptance:** AC-149 (Section 22). **Trace:** Tables: erasure_jobs; API: API-GOV-024, API-GOV-022; UI: UI-GOV-05 |
| FR-150 | M | Erasure jobs · Audit | The system shall reapply completed deletions when restoring a backup before opening access. **Acceptance:** AC-150 (Section 22). **Trace:** Tables: erasure_jobs; API: API-GOV-024, API-GOV-022; UI: UI-GOV-05 |


### 7.16 M16 Enterprise operations

*Capabilities:* identity providers provisioning events service sites recovery runs incident records. *Depends on:* JUR, IAM.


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

<a id="section-8"></a>


# 8. Business Rules

The following controls are proposed for acceptance testing. Examples use synthetic data.


### 8.1 Business Rule Register


| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-IAM-01 | Tenants | Reserve an authority code across deployments within the same installation. | Administrator records any exception. A second BMC fails with 409. |
| BR-IAM-02 | Users | Require verified enrolment before enabling a migrated account. | Administrator records any exception. Five imported profiles produce zero enabled logins. |
| BR-IAM-03 | Roles | Prevent combining intake and final authorization on one account. | Administrator records any exception. Adding approver to an intake clerk fails. |
| BR-GEO-01 | Provinces | Retain source branch codes including leading zeros. | Registrar records any exception. Code 02 survives export and import unchanged. |
| BR-GEO-02 | Districts | Filter districts by the selected parent province. | Registrar records any exception. Choosing P2 removes D1 of P1. |
| BR-GEO-03 | Communes | Reject a commune outside the selected district. | Registrar records any exception. C1 under D1 cannot be saved under D2. |
| BR-CUS-01 | Customers | Flag a future birth date without imposing an age threshold. | Intake clerk records any exception. Tomorrow fails with a field error. |
| BR-CUS-02 | Identities | Compare normalized identity keys within the authority without exposing full numbers. | Intake clerk records any exception. Two identical keys yield one masked candidate. |
| BR-CUS-03 | Addresses | Maintain birth and current residence as independent paths. | Intake clerk records any exception. Changing current village leaves all four birth levels intact. |
| BR-SIT-01 | Companies | Preserve the exact business name used on the application. | Intake clerk records any exception. Two spaces inside a submitted trading name survive preview. |
| BR-SIT-02 | Stores | Retain separate khmer and english stall numbers. | Intake clerk records any exception. 007 and ០០៧ appear in their respective layouts. |
| BR-SIT-03 | Site Addresses | Block certification when either required address rendering is absent. | Intake clerk records any exception. A missing Khmer line produces one correction. |
| BR-APP-01 | Operation Years | Reject overlapping submission windows for the same licence year. | Intake clerk records any exception. A second open 2027 window fails. |
| BR-APP-02 | Applications | Require an open year and a store belonging to the applicant. | Intake clerk records any exception. Store S2 owned by another person returns 422. |
| BR-APP-03 | Requirements | Version separate new and renewal checklists. | Intake clerk records any exception. A prior letter is required only on the renewal list. |
| BR-REV-01 | Assignments | Allow only one active reviewer for a revision. | Reviewer records any exception. Two simultaneous claims produce one winner. |
| BR-REV-02 | Findings | Block recommendation while any mandatory defect is open. | Reviewer records any exception. One unresolved stall mismatch blocks clearance. |
| BR-REV-03 | Corrections | Require a response and a reviewer confirmation for each defect. | Reviewer records any exception. A blank response leaves the finding open. |
| BR-LIC-01 | Number Series | Allocate numbers atomically within the approved series. | Approver records any exception. With the counter at 114, two concurrent reservations yield 115 and 116. |
| BR-LIC-02 | Letters | Issue once per approved decision and retain the original letter number on retry. | Approver records any exception. Two identical requests create one letter. |
| BR-LIC-03 | Letter Snapshots | Freeze names, premises, dates and both descriptions together. | Approver records any exception. A later surname change leaves the sealed digest unchanged. |
| BR-REN-01 | Renewals | Resolve the prior number to a single verified predecessor. | Intake clerk records any exception. Two matching historical numbers force manual selection. |
| BR-REN-02 | Eligibility | Compare predecessor owner and store before renewal. | Intake clerk records any exception. A different owner sends the case to review. |
| BR-REN-03 | Year Links | Require the target year to follow the predecessor year chronologically. | Intake clerk records any exception. A 2026 to 2026 renewal fails. |
| BR-DOC-01 | Templates | Distinguish new requests from renewal forms by template code. | Registrar records any exception. A renewal selects the old-licence request layout. |
| BR-DOC-02 | Certificates | Produce a certificate only from a sealed letter and approved layout. | Registrar records any exception. An unsealed letter produces no PDF. |
| BR-DOC-03 | Receipts | Distinguish an acknowledgement from a payment receipt. | Registrar records any exception. An acknowledgement has no monetary amount. |
| BR-RPT-01 | Periods | Use local month boundaries with an exclusive upper limit. | Analyst records any exception. January 1 at midnight is outside December. |
| BR-RPT-02 | District Totals | Group by the district captured at issue time. | Analyst records any exception. Seven new and three renewals give ten in D1. |
| BR-RPT-03 | Monthly Rows | Assign stable descending sequence by source letter id for legacy comparisons. | Analyst records any exception. IDs 19 and 12 receive ranks 1 and 2. |
| BR-MIG-01 | Batches | Recognize a previously staged access snapshot by digest. | Migration lead records any exception. A second upload of the same bytes creates no second batch. |
| BR-MIG-02 | Source Rows | Separate zero status from a verified approval. | Migration lead records any exception. 114 zero-status rows produce zero inferred approvals. |
| BR-MIG-03 | Crosswalks | Namespace each source key by table before assigning uuids. | Migration lead records any exception. Customer cid 4 and commune cid 4 remain distinct. |
| BR-AUD-01 | Events | Correlate a letter issue with decision and actor without logging national numbers. | Auditor records any exception. One successful issue yields one issue event. |
| BR-AUD-02 | Access Reviews | Flag grants retained after a division transfer. | Auditor records any exception. Two old district grants appear as two exceptions. |
| BR-AUD-03 | Holds | Prevent disposal during an active records hold. | Auditor records any exception. One held certificate survives a scheduled purge. |
| BR-JUR-01 | Jurisdictions | Bind each office to one jurisdiction, reporting time zone and licensing authority. | Only the first authority appears in search and numbering. Escalate exceptions to the policy manager. |
| BR-JUR-02 | Policy versions | Require independent approval and a nonoverlapping half-open effective interval for each policy version. | Exactly version 2 applies at midnight. Escalate exceptions to the policy manager. |
| BR-LOC-01 | Locale packs | Validate an ordered interface fallback chain without loops and preserve draft values across language changes. | The help label uses English and the same draft ID and entered names remain. Escalate exceptions to the localization lead. |
| BR-LOC-02 | Name forms | Store the verified full legal spelling for each applicable language without requiring two name parts. | One name appears without blank punctuation or a generated family name. Escalate exceptions to the localization lead. |
| BR-GOV-01 | Data policies | Associate each collected field with an approved purpose, role scope and retention trigger. | The unapproved field is absent from intake, API output and analytics. Escalate exceptions to the privacy officer. |
| BR-GOV-02 | Residency rules | Apply approved location restrictions to primary storage, object copies, logs, queues and backups. | The transfer stops before any object is written and an alert identifies the policy. Escalate exceptions to the privacy officer. |
| BR-OPS-01 | Identity providers | Map a verified enterprise identity to an authority by provider and stable subject. | The second identity receives no role and no linked session. Escalate exceptions to the operations lead. |
| BR-OPS-02 | Provisioning events | Disable departed staff and terminate all sessions within the agreed revocation interval. | Within 60 seconds neither session nor the grant permits access. Escalate exceptions to the operations lead. |

<a id="section-9"></a>


# 9. Non-Functional Requirements

Non-functional requirements are measurable. Targets marked "Proposed" are ICT BMC proposals pending stakeholder confirmation (Appendix M). The reference workload for performance targets is defined in NFR rows "Concurrent users" and "Large dataset handling". Security requirements are specified separately in Section 19.


### 9.1 Quality Attribute Requirements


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

The second profile is a test fixture. Its time zone and language options carry no assertion about national law. Each authority supplies its own operating calendar, release evidence and storage permissions. An empty list of permitted locations blocks activation.


### 9.4 Date and currency examples

For Cambodia, the start of 1 January 2027 local time is 17:00 UTC on 31 December 2026. An issue at 16:59:59 UTC is counted in December. Another one second later belongs to January. For a clock change, calculate both local midnights independently. Adding a fixed 24 hours to the earlier instant can put the next cutoff in the wrong hour.

In an isolated collection test, quantizing 10.1250 USD to two places with half-up rounding yields 10.13 USD. Retain 10.1250 as the input and the rule revision alongside the result. If a second receipt is 40,000 KHR, display two totals. There is no implied exchange rate, fee schedule or tax rate. Reject receipt creation when collection is disabled, except for nonmonetary acknowledgements.

<a id="section-10"></a>


# 10. Database Design


### 10.1 Storage model

PostgreSQL holds operational data. Map Access keys through batch-specific crosswalks. Each scoped table has one tenant_id column. Derive it from the session and enforce tenant-consistent foreign keys. Use UUID references even where source IDs are integers.


### 10.2 Normalized PostgreSQL Table Specifications

The data dictionary defines 80 tables. Each table lists its standard columns followed by table-specific columns; audit and versioning columns follow the kind definitions in Section 10.1. Keep mutable references normalized. Sealed print snapshots preserve historical spellings.


#### 10.2.1 tenants

Tenants used to reserve an authority code across deployments within the same installation. Module: M01 Staff access. Kind: global.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "global": id UUID PK, created_at, row_version. |
| office_code | TEXT | IDX | N | — | Office code for tenants. Preserve source formatting. |
| office_name | TEXT | — | N | — | Office name for tenants. Preserve source formatting. |


#### 10.2.2 users

Users used to require verified enrolment before enabling a migrated account. Module: M01 Staff access. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for users. Enforce the same authority on both sides. |
| login_name | TEXT | — | N | — | Login name for users. Preserve source formatting. |
| division | TEXT | — | N | — | Division for users. Preserve source formatting. |
| position | TEXT | — | N | — | Position for users. Preserve source formatting. |
| phone | TEXT | — | Y | — | Phone for users. Preserve source formatting. |


#### 10.2.3 roles

Roles used to prevent combining intake and final authorization on one account. Module: M01 Staff access. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for roles. Enforce the same authority on both sides. |
| role_code | TEXT | IDX | N | — | Role code for roles. Preserve source formatting. |
| title | TEXT | — | N | — | Title for roles. Preserve source formatting. |


#### 10.2.4 grants

Grants used to withdraw a district grant at the configured local boundary. Module: M01 Staff access. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| user_id | UUID | FK→users | N | — | User id for grants. Enforce the same authority on both sides. |
| role_id | UUID | FK→roles | N | — | Role id for grants. Enforce the same authority on both sides. |
| district_code | TEXT | IDX | Y | — | District code for grants. Preserve source formatting. |
| expires_on | DATE | — | N | — | Expires on for grants. Validate before commit. |


#### 10.2.5 sessions

Sessions used to invalidate refresh access on staff suspension. Module: M01 Staff access. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| user_id | UUID | FK→users | N | — | User id for sessions. Enforce the same authority on both sides. |
| valid_until | TIMESTAMPTZ | — | N | — | Valid until for sessions. Validate before commit. |
| device_ref | TEXT | — | N | — | Device ref for sessions. Preserve source formatting. |


#### 10.2.6 provinces

Provinces used to retain source branch codes including leading zeros. Module: M02 Administrative geography. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for provinces. Enforce the same authority on both sides. |
| branch_code | TEXT | IDX | N | — | Branch code for provinces. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for provinces. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for provinces. Preserve source formatting. |


#### 10.2.7 districts

Districts used to filter districts by the selected parent province. Module: M02 Administrative geography. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| province_id | UUID | FK→provinces | N | — | Province id for districts. Enforce the same authority on both sides. |
| district_code | TEXT | IDX | N | — | District code for districts. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for districts. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for districts. Preserve source formatting. |


#### 10.2.8 communes

Communes used to reject a commune outside the selected district. Module: M02 Administrative geography. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| district_id | UUID | FK→districts | N | — | District id for communes. Enforce the same authority on both sides. |
| commune_code | TEXT | IDX | N | — | Commune code for communes. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for communes. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for communes. Preserve source formatting. |


#### 10.2.9 villages

Villages used to distinguish duplicate village names by commune and source ID. Module: M02 Administrative geography. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| commune_id | UUID | FK→communes | N | — | Commune id for villages. Enforce the same authority on both sides. |
| village_code | TEXT | IDX | N | — | Village code for villages. Preserve source formatting. |
| name_kh | TEXT | — | N | — | Name kh for villages. Preserve source formatting. |
| name_en | TEXT | — | N | — | Name en for villages. Preserve source formatting. |


#### 10.2.10 geo_changes

Geo changes used to preserve issued address snapshots when a locality changes name. Module: M02 Administrative geography. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| village_id | UUID | FK→villages | N | — | Village id for geo changes. Enforce the same authority on both sides. |
| effective_on | DATE | — | N | — | Effective on for geo changes. Validate before commit. |
| reason | TEXT | — | N | — | Reason for geo changes. Preserve source formatting. |


#### 10.2.11 customers

Customers used to flag a future birth date without imposing an age threshold. Module: M03 Applicant register. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for customers. Enforce the same authority on both sides. |
| family_kh | TEXT | — | Y | — | Family kh for customers. Preserve source formatting. |
| given_kh | TEXT | — | Y | — | Given kh for customers. Preserve source formatting. |
| family_en | TEXT | — | Y | — | Family en for customers. Preserve source formatting. |
| given_en | TEXT | — | Y | — | Given en for customers. Preserve source formatting. |
| dob | DATE | — | Y | — | Dob for customers. Validate before commit. |
| gender | TEXT | — | Y | — | Gender for customers. Preserve source formatting. |
| nationality | TEXT | — | Y | — | Nationality for customers. Preserve source formatting. |
| phone | TEXT | — | Y | — | Phone for customers. Preserve source formatting. |


#### 10.2.12 identities

Identities used to compare normalized identity keys within the authority without exposing full numbers. Module: M03 Applicant register. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for identities. Enforce the same authority on both sides. |
| nid_ciphertext | TEXT | — | N | — | Nid ciphertext for identities. Preserve source formatting. |
| nid_match_key | TEXT | — | N | — | Nid match key for identities. Preserve source formatting. |


#### 10.2.13 addresses

Addresses used to maintain birth and current residence as independent paths. Module: M03 Applicant register. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| customer_id | UUID | FK→customers | N | — | Customer id for addresses. Enforce the same authority on both sides. |
| village_id | UUID | FK→villages | Y | — | Village id for addresses. Enforce the same authority on both sides. |
| address_kind | TEXT | — | N | — | Address kind for addresses. Preserve source formatting. |
| house_no | TEXT | IDX | Y | — | House no for addresses. Preserve source formatting. |
| street_no | TEXT | IDX | Y | — | Street no for addresses. Preserve source formatting. |
| group_no | TEXT | IDX | Y | — | Group no for addresses. Preserve source formatting. |


#### 10.2.14 aliases

Aliases used to find alternate English spellings without replacing Khmer legal names. Module: M03 Applicant register. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for aliases. Enforce the same authority on both sides. |
| spelling | TEXT | — | N | — | Spelling for aliases. Preserve source formatting. |
| locale | TEXT | — | N | — | Locale for aliases. Preserve source formatting. |


#### 10.2.15 duplicate_cases

Duplicate cases used to require a recorded decision before linking suspected duplicates. Module: M03 Applicant register. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for duplicate cases. Enforce the same authority on both sides. |
| other_ref | TEXT | — | N | — | Other ref for duplicate cases. Preserve source formatting. |
| reason | TEXT | — | N | — | Reason for duplicate cases. Preserve source formatting. |


#### 10.2.16 companies

Companies used to preserve the exact business name used on the application. Module: M04 Business premises. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for companies. Enforce the same authority on both sides. |
| trading_name | TEXT | — | N | — | Trading name for companies. Preserve source formatting. |


#### 10.2.17 stores

Stores used to retain separate Khmer and English stall numbers. Module: M04 Business premises. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| local_numbers | JSONB | — | Y | — | Language-tagged premises identifiers. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| company_id | UUID | FK→companies | N | — | Company id for stores. Enforce the same authority on both sides. |
| village_id | UUID | FK→villages | Y | — | Village id for stores. Enforce the same authority on both sides. |
| store_no_en | TEXT | — | Y | — | Store no en for stores. Preserve source formatting. |
| store_no_kh | TEXT | — | Y | — | Store no kh for stores. Preserve source formatting. |


#### 10.2.18 site_addresses

Site addresses used to block certification when either required address rendering is absent. Module: M04 Business premises. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| localized_lines | JSONB | — | Y | — | Verified address strings by official language. |
| store_id | UUID | FK→stores | N | — | Store id for site addresses. Enforce the same authority on both sides. |
| line_en | TEXT | — | Y | — | Line en for site addresses. Preserve source formatting. |
| line_kh | TEXT | — | Y | — | Line kh for site addresses. Preserve source formatting. |


#### 10.2.19 site_changes

Site changes used to version relocation independently from the owner’s residence. Module: M04 Business premises. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| store_id | UUID | FK→stores | N | — | Store id for site changes. Enforce the same authority on both sides. |
| effective_on | DATE | — | N | — | Effective on for site changes. Validate before commit. |
| reason | TEXT | — | N | — | Reason for site changes. Preserve source formatting. |


#### 10.2.20 site_checks

Site checks used to record premises findings against the inspected location version. Module: M04 Business premises. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| store_id | UUID | FK→stores | N | — | Store id for site checks. Enforce the same authority on both sides. |
| outcome | TEXT | — | N | — | Outcome for site checks. Preserve source formatting. |
| checked_on | DATE | — | N | — | Checked on for site checks. Validate before commit. |


#### 10.2.21 operation_years

Operation years used to reject overlapping submission windows for the same licence year. Module: M05 Application intake. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for operation years. Enforce the same authority on both sides. |
| year_value | TEXT | — | N | — | Year value for operation years. Preserve source formatting. |
| opens_on | DATE | — | N | — | Opens on for operation years. Validate before commit. |
| closes_on | DATE | — | N | — | Closes on for operation years. Validate before commit. |


#### 10.2.22 applications

Applications used to require an open year and a store belonging to the applicant. Module: M05 Application intake. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": id UUID PK, tenant_id RLS, status, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for applications. Enforce the same authority on both sides. |
| store_id | UUID | FK→stores | N | — | Store id for applications. Enforce the same authority on both sides. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for applications. Enforce the same authority on both sides. |
| request_kind | TEXT | — | N | — | Request kind for applications. Preserve source formatting. |
| submitted_at | TIMESTAMPTZ | — | Y | — | Submitted at for applications. Validate before commit. |


#### 10.2.23 requirements

Requirements used to version separate new and renewal checklists. Module: M05 Application intake. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for requirements. Enforce the same authority on both sides. |
| request_kind | TEXT | — | N | — | Request kind for requirements. Preserve source formatting. |
| item_code | TEXT | IDX | N | — | Item code for requirements. Preserve source formatting. |


#### 10.2.24 evidence

Evidence used to bind a clean attachment to exactly one checklist position. Module: M05 Application intake. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| application_id | UUID | FK→applications | N | — | Application id for evidence. Enforce the same authority on both sides. |
| requirement_id | UUID | FK→requirements | N | — | Requirement id for evidence. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for evidence. Preserve source formatting. |
| digest | TEXT | — | N | — | Digest for evidence. Preserve source formatting. |


#### 10.2.25 submissions

Submissions used to capture the submitted revision and prevent subsequent edits to it. Module: M05 Application intake. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| application_id | UUID | FK→applications | N | — | Application id for submissions. Enforce the same authority on both sides. |
| revision_no | INTEGER | IDX | N | — | Revision no for submissions. Validate before commit. |
| submitted_by | TEXT | — | N | — | Submitted by for submissions. Preserve source formatting. |


#### 10.2.26 assignments

Assignments used to allow only one active reviewer for a revision. Module: M06 Case review. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| submission_id | UUID | FK→submissions | N | — | Submission id for assignments. Enforce the same authority on both sides. |
| user_id | UUID | FK→users | N | — | User id for assignments. Enforce the same authority on both sides. |
| due_on | DATE | — | N | — | Due on for assignments. Validate before commit. |


#### 10.2.27 findings

Findings used to block recommendation while any mandatory defect is open. Module: M06 Case review. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| assignment_id | UUID | FK→assignments | N | — | Assignment id for findings. Enforce the same authority on both sides. |
| item_code | TEXT | IDX | N | — | Item code for findings. Preserve source formatting. |
| severity | TEXT | — | N | — | Severity for findings. Preserve source formatting. |
| note | TEXT | — | N | — | Note for findings. Preserve source formatting. |


#### 10.2.28 corrections

Corrections used to require a response and a reviewer confirmation for each defect. Module: M06 Case review. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| finding_id | UUID | FK→findings | N | — | Finding id for corrections. Enforce the same authority on both sides. |
| response | TEXT | — | N | — | Response for corrections. Preserve source formatting. |
| resolved_at | TIMESTAMPTZ | — | Y | — | Resolved at for corrections. Validate before commit. |


#### 10.2.29 recommendations

Recommendations used to bind the recommendation to the exact examined revision. Module: M06 Case review. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| assignment_id | UUID | FK→assignments | N | — | Assignment id for recommendations. Enforce the same authority on both sides. |
| outcome | TEXT | — | N | — | Outcome for recommendations. Preserve source formatting. |
| rationale | TEXT | — | N | — | Rationale for recommendations. Preserve source formatting. |


#### 10.2.30 decisions

Decisions used to require an independent approver and a reason for refusal. Module: M06 Case review. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| recommendation_id | UUID | FK→recommendations | N | — | Recommendation id for decisions. Enforce the same authority on both sides. |
| user_id | UUID | FK→users | N | — | User id for decisions. Enforce the same authority on both sides. |
| outcome | TEXT | — | N | — | Outcome for decisions. Preserve source formatting. |
| reason | TEXT | — | N | — | Reason for decisions. Preserve source formatting. |
| decided_at | TIMESTAMPTZ | — | N | — | Decided at for decisions. Validate before commit. |


#### 10.2.31 number_series

Number series used to allocate numbers atomically within the approved series. Module: M07 Licence letters. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for number series. Enforce the same authority on both sides. |
| prefix | TEXT | — | N | — | Prefix for number series. Preserve source formatting. |
| last_value | INTEGER | — | N | — | Last value for number series. Validate before commit. |


#### 10.2.32 letters

Letters used to issue once per approved decision and retain the original letter number on retry. Module: M07 Licence letters. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": id UUID PK, tenant_id RLS, status, created_at/by, updated_at/by, row_version. |
| issued_at | TIMESTAMPTZ | — | Y | — | Authoritative issue instant for new records. |
| series_id | UUID | FK→number_series | Y | — | Reference to number series allocated at issue. |
| civil_date | DATE | — | Y | — | Legal issue date in the authority calendar. |
| decision_id | UUID | FK→decisions | Y | — | Decision id for letters. Enforce the same authority on both sides. |
| customer_id | UUID | FK→customers | Y | — | Customer id for letters. Enforce the same authority on both sides. |
| store_id | UUID | FK→stores | Y | — | Store id for letters. Enforce the same authority on both sides. |
| operation_year_id | UUID | FK→operation_years | Y | — | Operation year id for letters. Enforce the same authority on both sides. |
| letter_no | TEXT | IDX | N | — | Letter no for letters. Preserve source formatting. |
| date_en | TEXT | — | Y | — | Date en for letters. Preserve source formatting. |
| date_kh | TEXT | — | Y | — | Date kh for letters. Preserve source formatting. |
| source_status | TEXT | — | Y | — | Source status for letters. Preserve source formatting. |
| description_en | TEXT | — | Y | — | Description en for letters. Preserve source formatting. |
| description_kh | TEXT | — | Y | — | Description kh for letters. Preserve source formatting. |


#### 10.2.33 letter_snapshots

Letter snapshots used to freeze names, premises, dates and both descriptions together. Module: M07 Licence letters. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| case_policy_id | UUID | FK→case_policies | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| letter_id | UUID | FK→letters | N | — | Letter id for letter snapshots. Enforce the same authority on both sides. |
| payload_json | JSONB | — | N | — | Payload json for letter snapshots. Validate before commit. |
| digest | TEXT | — | N | — | Digest for letter snapshots. Preserve source formatting. |


#### 10.2.34 voids

Voids used to retain a cancelled number with its explanation and prohibit reuse. Module: M07 Licence letters. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for voids. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for voids. Preserve source formatting. |
| authorized_by | TEXT | — | N | — | Authorized by for voids. Preserve source formatting. |


#### 10.2.35 replacements

Replacements used to retain both letters when correcting a printed certificate. Module: M07 Licence letters. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for replacements. Enforce the same authority on both sides. |
| successor_ref | TEXT | — | N | — | Successor ref for replacements. Preserve source formatting. |
| reason | TEXT | — | N | — | Reason for replacements. Preserve source formatting. |


#### 10.2.36 renewals

Renewals used to resolve the prior number to a single verified predecessor. Module: M08 Annual renewal. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": id UUID PK, tenant_id RLS, status, created_at/by, updated_at/by, row_version. |
| application_id | UUID | FK→applications | N | — | Application id for renewals. Enforce the same authority on both sides. |
| letter_id | UUID | FK→letters | N | — | Letter id for renewals. Enforce the same authority on both sides. |
| old_letter_no | TEXT | IDX | N | — | Old letter no for renewals. Preserve source formatting. |


#### 10.2.37 eligibility

Eligibility used to compare predecessor owner and store before renewal. Module: M08 Annual renewal. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for eligibility. Enforce the same authority on both sides. |
| result | TEXT | — | N | — | Result for eligibility. Preserve source formatting. |
| checked_at | TIMESTAMPTZ | — | N | — | Checked at for eligibility. Validate before commit. |


#### 10.2.38 year_links

Year links used to require the target year to follow the predecessor year chronologically. Module: M08 Annual renewal. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for year links. Enforce the same authority on both sides. |
| operation_year_id | UUID | FK→operation_years | N | — | Operation year id for year links. Enforce the same authority on both sides. |
| previous_year | TEXT | — | N | — | Previous year for year links. Preserve source formatting. |


#### 10.2.39 renewal_diffs

Renewal diffs used to highlight every changed bilingual premises field before submission. Module: M08 Annual renewal. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for renewal diffs. Enforce the same authority on both sides. |
| field_name | TEXT | — | N | — | Field name for renewal diffs. Preserve source formatting. |
| prior_value | TEXT | — | N | — | Prior value for renewal diffs. Preserve source formatting. |
| proposed_value | TEXT | — | N | — | Proposed value for renewal diffs. Preserve source formatting. |


#### 10.2.40 successions

Successions used to preserve prior coverage until the successor is issued. Module: M08 Annual renewal. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| renewal_id | UUID | FK→renewals | N | — | Renewal id for successions. Enforce the same authority on both sides. |
| letter_id | UUID | FK→letters | N | — | Letter id for successions. Enforce the same authority on both sides. |
| effective_on | DATE | — | N | — | Effective on for successions. Validate before commit. |


#### 10.2.41 templates

Templates used to distinguish new requests from renewal forms by template code. Module: M09 Document production. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| paper_format | TEXT | — | N | — | Page size approved with this revision. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for templates. Enforce the same authority on both sides. |
| form_kind | TEXT | — | N | — | Form kind for templates. Preserve source formatting. |
| locale | TEXT | — | N | — | Locale for templates. Preserve source formatting. |
| revision_no | INTEGER | IDX | N | — | Revision no for templates. Validate before commit. |


#### 10.2.42 certificates

Certificates used to produce a certificate only from a sealed letter and approved layout. Module: M09 Document production. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for certificates. Enforce the same authority on both sides. |
| template_id | UUID | FK→templates | N | — | Template id for certificates. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for certificates. Preserve source formatting. |
| digest | TEXT | — | N | — | Digest for certificates. Preserve source formatting. |


#### 10.2.43 receipts

Receipts used to distinguish an acknowledgement from a payment receipt. Module: M09 Document production. Kind: master.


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


#### 10.2.44 print_jobs

Print jobs used to restrict printing to approved versions and record copy count. Module: M09 Document production. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| template_id | UUID | FK→templates | N | — | Template id for print jobs. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for print jobs. Preserve source formatting. |
| copies | INTEGER | — | N | — | Copies for print jobs. Validate before commit. |


#### 10.2.45 reprints

Reprints used to require a reason and mark duplicate copies visibly. Module: M09 Document production. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| print_job_id | UUID | FK→print_jobs | N | — | Print job id for reprints. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for reprints. Preserve source formatting. |
| requested_by | TEXT | — | N | — | Requested by for reprints. Preserve source formatting. |


#### 10.2.46 periods

Periods used to use local month boundaries with an exclusive upper limit. Module: M10 Monthly reporting. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for periods. Enforce the same authority on both sides. |
| starts_on | DATE | — | N | — | Starts on for periods. Validate before commit. |
| ends_on | DATE | — | N | — | Ends on for periods. Validate before commit. |


#### 10.2.47 district_totals

District totals used to group by the district captured at issue time. Module: M10 Monthly reporting. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| territory_id | UUID | FK→territories | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| period_id | UUID | FK→periods | N | — | Period id for district totals. Enforce the same authority on both sides. |
| district_id | UUID | FK→districts | Y | — | District id for district totals. Enforce the same authority on both sides. |
| new_count | INTEGER | — | N | — | New count for district totals. Validate before commit. |
| renewal_count | INTEGER | — | N | — | Renewal count for district totals. Validate before commit. |


#### 10.2.48 monthly_rows

Monthly rows used to assign stable descending sequence by source letter ID for legacy comparisons. Module: M10 Monthly reporting. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| period_id | UUID | FK→periods | N | — | Period id for monthly rows. Enforce the same authority on both sides. |
| letter_id | UUID | FK→letters | N | — | Letter id for monthly rows. Enforce the same authority on both sides. |
| ordinal | INTEGER | — | N | — | Ordinal for monthly rows. Validate before commit. |


#### 10.2.49 report_runs

Report runs used to record filters and cutoff before producing district summaries. Module: M10 Monthly reporting. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| policy_ref | UUID | — | N | — | Policy used for scope and calendar. |
| zone_id | TEXT | — | N | — | Time zone at the report cutoff. |
| jurisdiction_id | UUID | FK→jurisdictions | Y | — | Required for new scoped records when applicable. Legacy rows use the migration crosswalk. |
| period_id | UUID | FK→periods | N | — | Period id for report runs. Enforce the same authority on both sides. |
| filter_json | JSONB | — | N | — | Filter json for report runs. Validate before commit. |
| as_of | TIMESTAMPTZ | — | N | — | As of for report runs. Validate before commit. |


#### 10.2.50 exports

Exports used to expire the download grant independently of the report. Module: M10 Monthly reporting. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| report_run_id | UUID | FK→report_runs | N | — | Report run id for exports. Enforce the same authority on both sides. |
| object_key | TEXT | — | N | — | Object key for exports. Preserve source formatting. |
| valid_until | TIMESTAMPTZ | — | N | — | Valid until for exports. Validate before commit. |


#### 10.2.51 batches

Batches used to recognize a previously staged Access snapshot by digest. Module: M11 Access migration. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for batches. Enforce the same authority on both sides. |
| file_digest | TEXT | — | N | — | File digest for batches. Preserve source formatting. |
| captured_at | TIMESTAMPTZ | — | N | — | Captured at for batches. Validate before commit. |


#### 10.2.52 source_rows

Source rows used to separate zero status from a verified approval. Module: M11 Access migration. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| batch_id | UUID | FK→batches | N | — | Batch id for source rows. Enforce the same authority on both sides. |
| table_name | TEXT | — | N | — | Table name for source rows. Preserve source formatting. |
| source_key | TEXT | — | N | — | Source key for source rows. Preserve source formatting. |
| row_digest | TEXT | — | N | — | Row digest for source rows. Preserve source formatting. |


#### 10.2.53 crosswalks

Crosswalks used to namespace each source key by table before assigning UUIDs. Module: M11 Access migration. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| source_row_id | UUID | FK→source_rows | N | — | Source row id for crosswalks. Enforce the same authority on both sides. |
| target_id | TEXT | — | N | — | Target id for crosswalks. Preserve source formatting. |
| target_table | TEXT | — | N | — | Target table for crosswalks. Preserve source formatting. |


#### 10.2.54 exceptions

Exceptions used to quarantine a broken reference without inventing a customer. Module: M11 Access migration. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| source_row_id | UUID | FK→source_rows | N | — | Source row id for exceptions. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for exceptions. Preserve source formatting. |
| resolution | TEXT | — | N | — | Resolution for exceptions. Preserve source formatting. |


#### 10.2.55 reconciliations

Reconciliations used to balance imported and held rows for each source table. Module: M11 Access migration. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| batch_id | UUID | FK→batches | N | — | Batch id for reconciliations. Enforce the same authority on both sides. |
| table_name | TEXT | — | N | — | Table name for reconciliations. Preserve source formatting. |
| loaded_count | INTEGER | — | N | — | Loaded count for reconciliations. Validate before commit. |
| held_count | INTEGER | — | N | — | Held count for reconciliations. Validate before commit. |


#### 10.2.56 events

Events used to correlate a letter issue with decision and actor without logging national numbers. Module: M12 Oversight and retention. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| request_ref | UUID | — | N | — | Correlation key for a single service transaction. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for events. Enforce the same authority on both sides. |
| actor_ref | TEXT | — | N | — | Actor ref for events. Preserve source formatting. |
| event_type | TEXT | — | N | — | Event type for events. Preserve source formatting. |
| object_ref | TEXT | — | N | — | Object ref for events. Preserve source formatting. |
| occurred_at | TIMESTAMPTZ | — | N | — | Occurred at for events. Validate before commit. |


#### 10.2.57 access_reviews

Access reviews used to flag grants retained after a division transfer. Module: M12 Oversight and retention. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| user_id | UUID | FK→users | N | — | User id for access reviews. Enforce the same authority on both sides. |
| reviewer_ref | TEXT | — | N | — | Reviewer ref for access reviews. Preserve source formatting. |
| outcome | TEXT | — | N | — | Outcome for access reviews. Preserve source formatting. |


#### 10.2.58 holds

Holds used to prevent disposal during an active records hold. Module: M12 Oversight and retention. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| letter_id | UUID | FK→letters | N | — | Letter id for holds. Enforce the same authority on both sides. |
| reason | TEXT | — | N | — | Reason for holds. Preserve source formatting. |
| starts_on | DATE | — | N | — | Starts on for holds. Validate before commit. |


#### 10.2.59 retention_rules

Retention rules used to disable automatic deletion until a retention schedule is approved. Module: M12 Oversight and retention. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for retention rules. Enforce the same authority on both sides. |
| record_kind | TEXT | — | N | — | Record kind for retention rules. Preserve source formatting. |
| duration_days | INTEGER | — | Y | — | Duration days for retention rules. Validate before commit. |


#### 10.2.60 disposals

Disposals used to recheck active holds immediately before removal. Module: M12 Oversight and retention. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| retention_rule_id | UUID | FK→retention_rules | N | — | Retention rule id for disposals. Enforce the same authority on both sides. |
| object_ref | TEXT | — | N | — | Object ref for disposals. Preserve source formatting. |
| authorized_by | TEXT | — | N | — | Authorized by for disposals. Preserve source formatting. |


#### 10.2.61 jurisdictions

Jurisdictions. Used to bind each office to one jurisdiction, reporting time zone and licensing authority. Module: M13 Jurisdiction policies. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| activation_state | TEXT | — | N | — | Draft, approved, active or suspended. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for jurisdictions. Reject foreign tenant references. |
| country_code | TEXT | IDX | N | — | Country code for jurisdictions. Validate against the active profile. |
| zone_id | UUID | — | N | — | Zone id for jurisdictions. Validate against the active profile. |
| office_ref | TEXT | — | N | — | Office ref for jurisdictions. Validate against the active profile. |


#### 10.2.62 policy_versions

Policy versions. Used to require independent approval and a nonoverlapping half-open effective interval for each policy version. Module: M13 Jurisdiction policies. Kind: master.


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


#### 10.2.63 licence_classes

Licence classes. Used to resolve permitted activities, required evidence and renewal window from the selected licence class. Module: M13 Jurisdiction policies. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| activity_codes | JSONB | — | N | — | List of activities covered by the authority decision. |
| policy_version_id | UUID | FK→policy_versions | N | — | Policy version id for licence classes. Reject foreign tenant references. |
| class_code | TEXT | IDX | N | — | Class code for licence classes. Validate against the active profile. |
| valid_months | INTEGER | — | N | — | Valid months for licence classes. Validate against the active profile. |
| renewal_days | INTEGER | — | N | — | Renewal days for licence classes. Validate against the active profile. |
| document_set | JSONB | — | N | — | Document set for licence classes. Validate against the active profile. |


#### 10.2.64 territories

Territories. Used to support variable-depth administrative trees with a designated reporting level. Module: M13 Jurisdiction policies. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| reporting_level | BOOLEAN | — | N | — | True for the reporting ancestor at the configured depth. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for territories. Reject foreign tenant references. |
| parent_id | UUID | FK→territories | Y | — | Parent id for territories. Reject foreign tenant references. |
| level_no | INTEGER | — | N | — | Level no for territories. Validate against the active profile. |
| local_code | TEXT | IDX | N | — | Local code for territories. Validate against the active profile. |
| localized_labels | JSONB | — | N | — | Localized labels for territories. Validate against the active profile. |


#### 10.2.65 case_policies

Case policies. Used to recheck policy validity when a pending application reaches decision or issue. Module: M13 Jurisdiction policies. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| submitted_policy_ref | UUID | — | N | — | Immutable reference to the policy in force on submission. |
| application_id | UUID | FK→applications | N | — | Application id for case policies. Reject foreign tenant references. |
| licence_class_id | UUID | FK→licence_classes | N | — | Licence class id for case policies. Reject foreign tenant references. |
| policy_version_id | UUID | FK→policy_versions | N | — | Policy version id for case policies. Reject foreign tenant references. |
| decision_basis | TEXT | — | Y | — | Decision basis for case policies. Validate against the active profile. |
| issue_basis | TEXT | — | Y | — | Issue basis for case policies. Validate against the active profile. |


#### 10.2.66 locale_packs

Locale packs. Used to validate an ordered interface fallback chain without loops and preserve draft values across language changes. Module: M14 Languages and formats. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for locale packs. Reject foreign tenant references. |
| language_tag | TEXT | — | N | — | Language tag for locale packs. Validate against the active profile. |
| direction | TEXT | — | N | — | Direction for locale packs. Validate against the active profile. |
| revision_no | INTEGER | — | N | — | Revision no for locale packs. Validate against the active profile. |
| fallback_tag | TEXT | — | Y | — | Fallback tag for locale packs. Validate against the active profile. |


#### 10.2.67 name_forms

Name forms. Used to store the verified full legal spelling for each applicable language without requiring two name parts. Module: M14 Languages and formats. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| customer_id | UUID | FK→customers | N | — | Customer id for name forms. Reject foreign tenant references. |
| language_tag | TEXT | — | N | — | Language tag for name forms. Validate against the active profile. |
| display_name | TEXT | — | N | — | Display name for name forms. Validate against the active profile. |
| script_code | TEXT | IDX | N | — | Script code for name forms. Validate against the active profile. |
| verified_by | TEXT | — | N | — | Verified by for name forms. Validate against the active profile. |


#### 10.2.68 format_profiles

Format profiles. Used to derive display dates from a civil date without moving the legal day when the viewer changes time zone. Module: M14 Languages and formats. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for format profiles. Reject foreign tenant references. |
| calendar_code | TEXT | IDX | N | — | Calendar code for format profiles. Validate against the active profile. |
| date_pattern | TEXT | — | N | — | Date pattern for format profiles. Validate against the active profile. |
| numbering_system | TEXT | — | N | — | Numbering system for format profiles. Validate against the active profile. |
| first_weekday | TEXT | — | N | — | First weekday for format profiles. Validate against the active profile. |


#### 10.2.69 currency_rules

Currency rules. Used to quantize optional payment receipts on the server under the active currency rule. Module: M14 Languages and formats. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for currency rules. Reject foreign tenant references. |
| currency_code | TEXT | IDX | N | — | Currency code for currency rules. Validate against the active profile. |
| fraction_digits | INTEGER | — | N | — | Fraction digits for currency rules. Validate against the active profile. |
| rounding_mode | TEXT | — | N | — | Rounding mode for currency rules. Validate against the active profile. |
| effective_at | TIMESTAMPTZ | IDX | N | — | Effective at for currency rules. Store UTC instant. |


#### 10.2.70 template_reviews

Template reviews. Used to require an approved proof for each mandatory document language and variant. Module: M14 Languages and formats. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| template_id | UUID | FK→templates | N | — | Template id for template reviews. Reject foreign tenant references. |
| locale_pack_id | UUID | FK→locale_packs | N | — | Locale pack id for template reviews. Reject foreign tenant references. |
| font_digest | TEXT | — | N | — | Font digest for template reviews. Validate against the active profile. |
| proof_ref | TEXT | — | Y | — | Proof ref for template reviews. Validate against the active profile. |
| reviewer_id | UUID | — | Y | — | Reviewer id for template reviews. Validate against the active profile. |


#### 10.2.71 data_policies

Data policies. Used to associate each collected field with an approved purpose, role scope and retention trigger. Module: M15 Privacy and data governance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| retention_trigger | TEXT | — | N | — | Event from which the approved period begins. |
| allowed_roles | JSONB | — | N | — | Roles eligible for this purpose. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for data policies. Reject foreign tenant references. |
| purpose_code | TEXT | IDX | N | — | Purpose code for data policies. Validate against the active profile. |
| field_scope | JSONB | — | N | — | Field scope for data policies. Validate against the active profile. |
| duration_days | INTEGER | — | N | — | Duration days for data policies. Validate against the active profile. |
| basis_ref | TEXT | — | N | — | Basis ref for data policies. Validate against the active profile. |


#### 10.2.72 residency_rules

Residency rules. Used to apply approved location restrictions to primary storage, object copies, logs, queues and backups. Module: M15 Privacy and data governance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| effective_at | TIMESTAMPTZ | — | N | — | First permitted use of this rule. |
| jurisdiction_id | UUID | FK→jurisdictions | N | — | Jurisdiction id for residency rules. Reject foreign tenant references. |
| dataset_type | TEXT | — | N | — | Dataset type for residency rules. Validate against the active profile. |
| allowed_regions | JSONB | — | N | — | Allowed regions for residency rules. Validate against the active profile. |
| provider_ref | TEXT | — | N | — | Provider ref for residency rules. Validate against the active profile. |


#### 10.2.73 privacy_cases

Privacy cases. Used to verify the requester and compute the review deadline using the approved local calendar. Module: M15 Privacy and data governance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| review_state | TEXT | — | N | — | Received, verified, decided, delivered or closed. |
| reviewer_ref | UUID | — | Y | — | Assigned privacy reviewer. |
| customer_id | UUID | FK→customers | N | — | Customer id for privacy cases. Reject foreign tenant references. |
| request_type | TEXT | — | N | — | Request type for privacy cases. Validate against the active profile. |
| verified_at | TIMESTAMPTZ | IDX | Y | — | Verified at for privacy cases. Store UTC instant. |
| deadline_at | TIMESTAMPTZ | IDX | N | — | Deadline at for privacy cases. Store UTC instant. |
| decision_ref | TEXT | — | Y | — | Decision ref for privacy cases. Validate against the active profile. |


#### 10.2.74 disclosures

Disclosures. Used to release only fields approved for the verified recipient through a short-lived grant. Module: M15 Privacy and data governance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| consumed_at | TIMESTAMPTZ | — | Y | — | Null until the first successful retrieval. |
| privacy_case_id | UUID | FK→privacy_cases | N | — | Privacy case id for disclosures. Reject foreign tenant references. |
| purpose_code | TEXT | IDX | N | — | Purpose code for disclosures. Validate against the active profile. |
| recipient_ref | TEXT | — | N | — | Recipient ref for disclosures. Validate against the active profile. |
| manifest_digest | TEXT | — | N | — | Manifest digest for disclosures. Validate against the active profile. |
| expires_at | TIMESTAMPTZ | IDX | N | — | Expires at for disclosures. Store UTC instant. |


#### 10.2.75 erasure_jobs

Erasure jobs. Used to recheck the retention trigger and active holds immediately before deleting eligible personal data. Module: M15 Privacy and data governance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| privacy_case_id | UUID | FK→privacy_cases | N | — | Privacy case id for erasure jobs. Reject foreign tenant references. |
| hold_id | UUID | FK→holds | Y | — | Hold id for erasure jobs. Reject foreign tenant references. |
| scheduled_at | TIMESTAMPTZ | IDX | N | — | Scheduled at for erasure jobs. Store UTC instant. |
| outcome | TEXT | — | Y | — | Outcome for erasure jobs. Validate against the active profile. |
| proof_ref | TEXT | — | Y | — | Proof ref for erasure jobs. Validate against the active profile. |


#### 10.2.76 identity_providers

Identity providers. Used to map a verified enterprise identity to an authority by provider and stable subject. Module: M16 Enterprise operations. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for identity providers. Reject foreign tenant references. |
| issuer | TEXT | — | N | — | Issuer for identity providers. Validate against the active profile. |
| client_ref | TEXT | — | N | — | Client ref for identity providers. Validate against the active profile. |
| allowed_groups | JSONB | — | N | — | Allowed groups for identity providers. Validate against the active profile. |
| enabled_at | TIMESTAMPTZ | IDX | Y | — | Enabled at for identity providers. Store UTC instant. |


#### 10.2.77 provisioning_events

Provisioning events. Used to disable departed staff and terminate all sessions within the agreed revocation interval. Module: M16 Enterprise operations. Kind: master.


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


#### 10.2.78 service_sites

Service sites. Used to confirm residency eligibility and fence the previous writer before enabling a standby. Module: M16 Enterprise operations. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| writer_lease_until | TIMESTAMPTZ | — | Y | — | Exclusive write authorization expiry. |
| residency_rule_id | UUID | FK→residency_rules | N | — | Residency rule id for service sites. Reject foreign tenant references. |
| region_code | TEXT | IDX | N | — | Region code for service sites. Validate against the active profile. |
| site_role | TEXT | — | N | — | Site role for service sites. Validate against the active profile. |
| health_at | TIMESTAMPTZ | IDX | N | — | Health at for service sites. Store UTC instant. |
| fence_epoch | INTEGER | — | N | — | Fence epoch for service sites. Validate against the active profile. |


#### 10.2.79 recovery_runs

Recovery runs. Used to compare restored decisions, sealed payloads and series high-water values before reopening. Module: M16 Enterprise operations. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| service_site_id | UUID | FK→service_sites | N | — | Service site id for recovery runs. Reject foreign tenant references. |
| started_at | TIMESTAMPTZ | IDX | N | — | Started at for recovery runs. Store UTC instant. |
| restored_at | TIMESTAMPTZ | IDX | Y | — | Restored at for recovery runs. Store UTC instant. |
| checkpoint_ref | TEXT | — | N | — | Checkpoint ref for recovery runs. Validate against the active profile. |
| evidence_ref | TEXT | — | N | — | Evidence ref for recovery runs. Validate against the active profile. |


#### 10.2.80 incident_records

Incident records. Used to route service or privacy incidents to named responders under the authority response plan. Module: M16 Enterprise operations. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": id UUID PK, tenant_id via explicit FK or RLS scope, created_at/by, updated_at/by, row_version. |
| response_log | JSONB | — | N | — | Timestamped events, owners and evidence pointers. |
| tenant_id | UUID | FK→tenants | N | — | Tenant id for incident records. Reject foreign tenant references. |
| severity | TEXT | — | N | — | Severity for incident records. Validate against the active profile. |
| detected_at | TIMESTAMPTZ | IDX | N | — | Detected at for incident records. Store UTC instant. |
| owner_ref | TEXT | — | N | — | Owner ref for incident records. Validate against the active profile. |
| review_due_at | TIMESTAMPTZ | IDX | N | — | Review due at for incident records. Store UTC instant. |


### 10.3 Integrity

Create unique indexes on authority plus series and letter number, approved decision for live letters, and batch plus table plus source key. Disallow a second active successor for the same predecessor and target year. Retain contradictory legacy values in quarantine.


### 10.3.1 Scope and migration invariants

For new offices require a jurisdiction reference on each operating year and number series. For each case require a policy binding before submission and a sealed policy reference on issue. Reject mismatches between the authority of a store, applicant, policy, role grant and application. Exclude existing unverified imports from live issuance.

Preserve the four legacy geography tables as Cambodia reference data. Crosswalk each place to one territory path. In new profiles store the selected territory and derive its reporting ancestor. Reject a grant covering no territory unless an explicit authority-wide grant was independently approved. A customer address cannot grant access to that customer's premises.

Language-specific columns may be null outside their original profile. Validate the mandatory language set on verified name_forms, site_addresses.localized_lines and approved templates before issue. Use immutable letter_snapshots for every reprint. Never substitute current translations for archived legal text.


### 10.3.2 Transaction constraints


| Operation | Consistency boundary | Conflict result |
|---|---|---|
| Ratify | Lock authority and class, then test effective interval overlap and author identity. | Keep earlier version unchanged. Return affected version IDs only to authorized reviewers. |
| Reserve | Serialize inside the assigned series. Enforce one issuance per decision and one number per series. | Replay returns the original reference. A different payload on the same key fails. |
| Disclose | Recheck requester, field manifest, grant expiry and consumption in one transaction. | Only the first successful exchange can open the download. |
| Promote | Compare control epoch, regional allowlist and writer lease before transferring ownership. | Losing replica stays read-only. |


### 10.4 Concurrency

Lock decision, predecessor if present, then series in that order. Compare row_version before updating. Commit the counter, letter, print payload and event together. A failed transaction leaves no printable file.

<a id="section-11"></a>


# 11. Entity Relationship Diagram (ERD)

The ERDs are generated from the foreign keys of the data dictionary, so cardinalities always match Section 10.2: `||--o{` mandatory parent with zero or more children; `|o--o{` optional parent; `||--|{` header with one or more lines. Standard ownership references (tenant, branch, created_by) are omitted from the drawings for legibility. The first diagram is a conceptual overview of core entities; the following diagrams cover each functional area.


### 11.1 Conceptual Overview

![Conceptual ERD of core entities](MBL_figures_v2/erd_core.png)

*Figure 3. Conceptual ERD of core entities*


### 11.2 Staff access

![ERD — Staff access](MBL_figures_v2/erd_02.png)

*Figure 4. ERD — Staff access*


### 11.3 Administrative geography

![ERD — Administrative geography](MBL_figures_v2/erd_03.png)

*Figure 5. ERD — Administrative geography*


### 11.4 Applicant register

![ERD — Applicant register](MBL_figures_v2/erd_04.png)

*Figure 6. ERD — Applicant register*


### 11.5 Business premises

![ERD — Business premises](MBL_figures_v2/erd_05.png)

*Figure 7. ERD — Business premises*


### 11.6 Application intake

![ERD — Application intake](MBL_figures_v2/erd_06.png)

*Figure 8. ERD — Application intake*


### 11.7 Case review

![ERD — Case review](MBL_figures_v2/erd_07.png)

*Figure 9. ERD — Case review*


### 11.8 Licence letters

![ERD — Licence letters](MBL_figures_v2/erd_08.png)

*Figure 10. ERD — Licence letters*


### 11.9 Annual renewal

![ERD — Annual renewal](MBL_figures_v2/erd_09.png)

*Figure 11. ERD — Annual renewal*


### 11.10 Document production

![ERD — Document production](MBL_figures_v2/erd_10.png)

*Figure 12. ERD — Document production*

Tables in this area without foreign-key relationships to other tables of the area (they relate only through standard ownership columns such as tenant_id or created_by): `receipts`.


### 11.11 Monthly reporting

![ERD — Monthly reporting](MBL_figures_v2/erd_11.png)

*Figure 13. ERD — Monthly reporting*


### 11.12 Access migration

![ERD — Access migration](MBL_figures_v2/erd_12.png)

*Figure 14. ERD — Access migration*


### 11.13 Oversight and retention

![ERD — Oversight and retention](MBL_figures_v2/erd_13.png)

*Figure 15. ERD — Oversight and retention*

Tables in this area without foreign-key relationships to other tables of the area (they relate only through standard ownership columns such as tenant_id or created_by): `events`, `access_reviews`, `holds`.


### 11.14 Jurisdiction policies

![ERD — Jurisdiction policies](MBL_figures_v2/erd_14.png)

*Figure 16. ERD — Jurisdiction policies*


### 11.15 Languages and formats

![ERD — Languages and formats](MBL_figures_v2/erd_15.png)

*Figure 17. ERD — Languages and formats*

Tables in this area without foreign-key relationships to other tables of the area (they relate only through standard ownership columns such as tenant_id or created_by): `name_forms`, `format_profiles`, `currency_rules`.


### 11.16 Privacy and data governance

![ERD — Privacy and data governance](MBL_figures_v2/erd_16.png)

*Figure 18. ERD — Privacy and data governance*

Tables in this area without foreign-key relationships to other tables of the area (they relate only through standard ownership columns such as tenant_id or created_by): `data_policies`, `residency_rules`.


### 11.17 Enterprise operations

![ERD — Enterprise operations](MBL_figures_v2/erd_17.png)

*Figure 19. ERD — Enterprise operations*

Tables in this area without foreign-key relationships to other tables of the area (they relate only through standard ownership columns such as tenant_id or created_by): `incident_records`.

<a id="section-12"></a>


# 12. System Architecture

![Three-tier architecture with modular monolith backend](MBL_figures_v2/three_tier.png)

*Figure 20. Three-tier architecture with modular monolith backend*


### 12.1 Client

Next.js with TypeScript, Tailwind and shadcn/ui presents bilingual forms. Keep sensitive drafts out of browser storage.


### 12.2 Services

FastAPI validates requests with Pydantic. SQLAlchemy 2 opens a transaction with scoped PostgreSQL policies. Enforce state transitions in services, including calls from workers.


### 12.3 Jobs

Use Redis for queued render and export work. Recover pending jobs from durable print_jobs or report_runs after a queue loss.


### 12.4 Storage

Store private PDFs in MinIO or S3. Publish a file reference only after checking that its digest matches the recorded output.


### 12.5 Topology

Use separate networks for the proxy and data services. Cloud deployments isolate authorities with row-level security. Basic on-premises installations use one authority and the same policy checks.


### 12.6 Deployment and recovery tiers

Use the standard 99.5% target for the basic cloud service. A separately selected redundant tier targets 99.9% including planned outages. Calculate availability for each authority from successful authorized synthetic probes at one-minute intervals, retaining exact outage timestamps. Count a failed core flow from its first confirmed failure through the first successful recovery probe. Merge overlapping outages. During a 30-day month the redundant tier has 43,200 minutes and a 43.2-minute outage budget.

A single Compose host supports development or basic on-premises operation. The redundant tier requires independently failure-tested application replicas, database failover and storage within approved locations. A backup copy alone cannot serve traffic. The quarterly recovery test starts at loss of service and ends after case reconciliation and independent approval. Report recovery time and data loss separately.


### 12.7 Recovery decision example

The standby shows counter 114. The issued-document archive contains a signed original numbered 115. Fence the previous writer, stop numbering and compare decision, event and document digests. If a committed event is found, restore its full transaction and reconcile the counter. If the evidence is insufficient, quarantine the disputed number and refer the case to the registry director. Never regenerate 115 for a different person. Release the writer only after the independent verifier records the disposition.

![Docker deployment architecture](MBL_figures_v2/deploy.png)

*Figure 21. Docker deployment architecture*

**Authentication flow.** The sequence below shows login, MFA and token use; see the identity and access requirements in Section 7 and Section 19.

![Authentication and token sequence](MBL_figures_v2/auth.png)

*Figure 22. Authentication and token sequence*

The decision and number must be locked in one transaction.

![Atomic issue](MBL_figures_v2/posting.png)

*Figure 23. Atomic issue*

<a id="section-13"></a>


# 13. System Workflows

This section specifies 16 end-to-end business workflows. Each workflow lists actors, preconditions, trigger, main and alternative flows, exceptions, document statuses, approval gates, database changes, accounting impact, related functional requirements, audit requirements and acceptance criteria. Diagrams are provided for the critical workflows; document state machines are in Appendix H.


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

![Lifecycle](MBL_figures_v2/wf_processIAM.png)

*Figure 24. Lifecycle*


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

![Administrative geography](MBL_figures_v2/wf_processGEO.png)

*Figure 25. Administrative geography*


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

![Applicant register](MBL_figures_v2/wf_processCUS.png)

*Figure 26. Applicant register*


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

![Business premises](MBL_figures_v2/wf_processSIT.png)

*Figure 27. Business premises*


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

![Application intake](MBL_figures_v2/wf_processAPP.png)

*Figure 28. Application intake*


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

![Case review](MBL_figures_v2/wf_processREV.png)

*Figure 29. Case review*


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

![Licence letters](MBL_figures_v2/wf_processLIC.png)

*Figure 30. Licence letters*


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

![Annual renewal](MBL_figures_v2/wf_processREN.png)

*Figure 31. Annual renewal*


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

![Document production](MBL_figures_v2/wf_processDOC.png)

*Figure 32. Document production*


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

![Monthly reporting](MBL_figures_v2/wf_processRPT.png)

*Figure 33. Monthly reporting*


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

![Access migration](MBL_figures_v2/wf_processMIG.png)

*Figure 34. Access migration*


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

![Oversight and retention](MBL_figures_v2/wf_processAUD.png)

*Figure 35. Oversight and retention*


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

![Publish an authority profile](MBL_figures_v2/wf_globalJUR.png)

*Figure 36. Publish an authority profile*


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

![Release a translated certificate](MBL_figures_v2/wf_globalLOC.png)

*Figure 37. Release a translated certificate*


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

![Handle a personal data request](MBL_figures_v2/wf_globalGOV.png)

*Figure 38. Handle a personal data request*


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

![Recover an authority service](MBL_figures_v2/wf_globalOPS.png)

*Figure 39. Recover an authority service*

<a id="section-14"></a>


# 14. User Interface Requirements

Next.js staff workspace with bilingual forms and scoped search. Every screen in this section maps to authorized backend endpoints (Section 14.4); controls for actions the user is not permitted to perform are hidden, and the backend enforces the same permissions.


### 14.1 Navigation

- **Staff access**: Tenants (UI-IAM-01); Users (UI-IAM-02); Roles (UI-IAM-03); Grants (UI-IAM-04); Sessions (UI-IAM-05)

- **Administrative geography**: Provinces (UI-GEO-01); Districts (UI-GEO-02); Communes (UI-GEO-03); Villages (UI-GEO-04); Geo Changes (UI-GEO-05)

- **Applicant register**: Customers (UI-CUS-01); Identities (UI-CUS-02); Addresses (UI-CUS-03); Aliases (UI-CUS-04); Duplicate Cases (UI-CUS-05)

- **Business premises**: Companies (UI-SIT-01); Stores (UI-SIT-02); Site Addresses (UI-SIT-03); Site Changes (UI-SIT-04); Site Checks (UI-SIT-05)

- **Application intake**: Operation Years (UI-APP-01); Applications (UI-APP-02); Requirements (UI-APP-03); Evidence (UI-APP-04); Submissions (UI-APP-05)

- **Case review**: Assignments (UI-REV-01); Findings (UI-REV-02); Corrections (UI-REV-03); Recommendations (UI-REV-04); Decisions (UI-REV-05)

- **Licence letters**: Number Series (UI-LIC-01); Letters (UI-LIC-02); Letter Snapshots (UI-LIC-03); Voids (UI-LIC-04); Replacements (UI-LIC-05)

- **Annual renewal**: Renewals (UI-REN-01); Eligibility (UI-REN-02); Year Links (UI-REN-03); Renewal Diffs (UI-REN-04); Successions (UI-REN-05)

- **Document production**: Templates (UI-DOC-01); Certificates (UI-DOC-02); Receipts (UI-DOC-03); Print Jobs (UI-DOC-04); Reprints (UI-DOC-05)

- **Monthly reporting**: Periods (UI-RPT-01); District Totals (UI-RPT-02); Monthly Rows (UI-RPT-03); Report Runs (UI-RPT-04); Exports (UI-RPT-05)

- **Access migration**: Batches (UI-MIG-01); Source Rows (UI-MIG-02); Crosswalks (UI-MIG-03); Exceptions (UI-MIG-04); Reconciliations (UI-MIG-05)

- **Oversight and retention**: Events (UI-AUD-01); Access Reviews (UI-AUD-02); Holds (UI-AUD-03); Retention Rules (UI-AUD-04); Disposals (UI-AUD-05)

- **Jurisdiction policies**: Jurisdictions (UI-JUR-01); Policy versions (UI-JUR-02); Licence classes (UI-JUR-03); Territories (UI-JUR-04); Case policies (UI-JUR-05)

- **Languages and formats**: Locale packs (UI-LOC-01); Name forms (UI-LOC-02); Format profiles (UI-LOC-03); Currency rules (UI-LOC-04); Template reviews (UI-LOC-05)

- **Privacy and data governance**: Data policies (UI-GOV-01); Residency rules (UI-GOV-02); Privacy cases (UI-GOV-03); Disclosures (UI-GOV-04); Erasure jobs (UI-GOV-05)

- **Enterprise operations**: Identity providers (UI-OPS-01); Provisioning events (UI-OPS-02); Service sites (UI-OPS-03); Recovery runs (UI-OPS-04); Incident records (UI-OPS-05)

Show office and year in the header. Preserve filter state after opening a result. A change of province clears the three lower selections and announces the reset in the current language.


### 14.1.1 Interaction and accessibility


| Screen | Normal path | Failure or empty state | Verification |
|---|---|---|---|
| UI-JUR-02 | Compare effective dates and old and new obligations side by side. | Display the conflicting interval and disable ratification. | Tab to each changed obligation and read the old value before the new value. |
| UI-LOC-05 | Preview each language proof at actual print scale. | Show missing glyphs and overflow by page. | Review the longest permitted name in every required script. |
| UI-GOV-03 | Verify the person and preview the disclosure manifest. | Hide the case body until verification is recorded. | Reviewer sees the number and reason for withheld fields without their values. |
| UI-OPS-03 | Compare primary and standby region, lease and checkpoint. | Disable promotion when eligibility is unknown. | A keyboard user can inspect the reason without enabling the action. |

At small widths, stack field groups and keep the selected case reference visible. Use text for all status indicators. When an edit conflicts, retain the local draft in memory, show the latest server revision and require explicit reconciliation. On sign-out remove all private form data.

![Application navigation map (top-level sidebar groups)](MBL_figures_v2/nav.png)

*Figure 40. Application navigation map (top-level sidebar groups)*

**Representative wireframes.** The wireframes below are low-fidelity layouts for key screens; final visual design follows the component library and ICT BMC branding.

![Wireframe — Staff access (UI-IAM-01)](MBL_figures_v2/wire_wIAM.png)

*Figure 41. Wireframe — Staff access (UI-IAM-01)*

![Wireframe — Administrative geography (UI-GEO-01)](MBL_figures_v2/wire_wGEO.png)

*Figure 42. Wireframe — Administrative geography (UI-GEO-01)*

![Wireframe — Applicant register (UI-CUS-01)](MBL_figures_v2/wire_wCUS.png)

*Figure 43. Wireframe — Applicant register (UI-CUS-01)*

![Wireframe — Business premises (UI-SIT-01)](MBL_figures_v2/wire_wSIT.png)

*Figure 44. Wireframe — Business premises (UI-SIT-01)*

![Wireframe — Application intake (UI-APP-01)](MBL_figures_v2/wire_wAPP.png)

*Figure 45. Wireframe — Application intake (UI-APP-01)*

![Wireframe — Case review (UI-REV-01)](MBL_figures_v2/wire_wREV.png)

*Figure 46. Wireframe — Case review (UI-REV-01)*

![Wireframe — Licence letters (UI-LIC-01)](MBL_figures_v2/wire_wLIC.png)

*Figure 47. Wireframe — Licence letters (UI-LIC-01)*

![Wireframe — Annual renewal (UI-REN-01)](MBL_figures_v2/wire_wREN.png)

*Figure 48. Wireframe — Annual renewal (UI-REN-01)*

![Wireframe — Document production (UI-DOC-01)](MBL_figures_v2/wire_wDOC.png)

*Figure 49. Wireframe — Document production (UI-DOC-01)*

![Wireframe — Monthly reporting (UI-RPT-01)](MBL_figures_v2/wire_wRPT.png)

*Figure 50. Wireframe — Monthly reporting (UI-RPT-01)*

![Wireframe — Access migration (UI-MIG-01)](MBL_figures_v2/wire_wMIG.png)

*Figure 51. Wireframe — Access migration (UI-MIG-01)*

![Wireframe — Oversight and retention (UI-AUD-01)](MBL_figures_v2/wire_wAUD.png)

*Figure 52. Wireframe — Oversight and retention (UI-AUD-01)*

![Wireframe — Jurisdiction policies (UI-JUR-01)](MBL_figures_v2/wire_globalJUR.png)

*Figure 53. Wireframe — Jurisdiction policies (UI-JUR-01)*

![Wireframe — Languages and formats (UI-LOC-01)](MBL_figures_v2/wire_globalLOC.png)

*Figure 54. Wireframe — Languages and formats (UI-LOC-01)*

![Wireframe — Privacy and data governance (UI-GOV-01)](MBL_figures_v2/wire_globalGOV.png)

*Figure 55. Wireframe — Privacy and data governance (UI-GOV-01)*

![Wireframe — Enterprise operations (UI-OPS-01)](MBL_figures_v2/wire_globalOPS.png)

*Figure 56. Wireframe — Enterprise operations (UI-OPS-01)*


### 14.2 Module-by-Module UI Specifications


#### 14.2.1 M01 Staff access


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-IAM-01 | Staff access › Tenants | /tenants | Reserve an authority code across deployments within the same installation. | Filterable list with detail drawer. Show office code, office name. | Search, inspect, register | iam.tenants: API-IAM-001–005 |
| UI-IAM-02 | Staff access › Users | /users | Require verified enrolment before enabling a migrated account. | Filterable list with detail drawer. Show tenants, login name, division, position, phone. | Search, inspect, activate | iam.users: API-IAM-006–010 |
| UI-IAM-03 | Staff access › Roles | /roles | Prevent combining intake and final authorization on one account. | Filterable list with detail drawer. Show tenants, role code, title. | Search, inspect, assign | iam.roles: API-IAM-011–015 |
| UI-IAM-04 | Staff access › Grants | /grants | Withdraw a district grant at the configured local boundary. | Filterable list with detail drawer. Show users, roles, district code, expires on. | Search, inspect, expire | iam.grants: API-IAM-016–020 |
| UI-IAM-05 | Staff access › Sessions | /sessions | Invalidate refresh access on staff suspension. | Filterable list with detail drawer. Show users, valid until, device ref. | Search, inspect, revoke | iam.sessions: API-IAM-021–027 |


#### 14.2.2 M02 Administrative geography


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-GEO-01 | Administrative geography › Provinces | /provinces | Retain source branch codes including leading zeros. | Filterable list with detail drawer. Show tenants, branch code, name kh, name en. | Search, inspect, publish | geo.provinces: API-GEO-001–005 |
| UI-GEO-02 | Administrative geography › Districts | /districts | Filter districts by the selected parent province. | Filterable list with detail drawer. Show provinces, district code, name kh, name en. | Search, inspect, validate | geo.districts: API-GEO-006–010 |
| UI-GEO-03 | Administrative geography › Communes | /communes | Reject a commune outside the selected district. | Filterable list with detail drawer. Show districts, commune code, name kh, name en. | Search, inspect, verify | geo.communes: API-GEO-011–015 |
| UI-GEO-04 | Administrative geography › Villages | /villages | Distinguish duplicate village names by commune and source id. | Filterable list with detail drawer. Show communes, village code, name kh, name en. | Search, inspect, resolve | geo.villages: API-GEO-016–020 |
| UI-GEO-05 | Administrative geography › Geo Changes | /geo-changes | Preserve issued address snapshots when a locality changes name. | Filterable list with detail drawer. Show villages, effective on, reason. | Search, inspect, apply | geo.geo_changes: API-GEO-021–025 |


#### 14.2.3 M03 Applicant register


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-CUS-01 | Applicant register › Customers | /customers | Flag a future birth date without imposing an age threshold. | Filterable list with detail drawer. Show tenants, family kh, given kh, family en, given en, dob, gender, nationality, phone. | Search, inspect, check | cus.customers: API-CUS-001–005 |
| UI-CUS-02 | Applicant register › Identities | /identities | Compare normalized identity keys within the authority without exposing full numbers. | Filterable list with detail drawer. Show customers, nid ciphertext, nid match key. | Search, inspect, match | cus.identities: API-CUS-006–010 |
| UI-CUS-03 | Applicant register › Addresses | /addresses | Maintain birth and current residence as independent paths. | Filterable list with detail drawer. Show customers, villages, address kind, house no, street no, group no. | Search, inspect, confirm | cus.addresses: API-CUS-011–015 |
| UI-CUS-04 | Applicant register › Aliases | /aliases | Find alternate english spellings without replacing khmer legal names. | Filterable list with detail drawer. Show customers, spelling, locale. | Search, inspect, index | cus.aliases: API-CUS-016–020 |
| UI-CUS-05 | Applicant register › Duplicate Cases | /duplicate-cases | Require a recorded decision before linking suspected duplicates. | Filterable list with detail drawer. Show customers, other ref, reason. | Search, inspect, resolve | cus.duplicate_cases: API-CUS-021–025 |


#### 14.2.4 M04 Business premises


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-SIT-01 | Business premises › Companies | /companies | Preserve the exact business name used on the application. | Filterable list with detail drawer. Show customers, trading name. | Search, inspect, verify | sit.companies: API-SIT-001–005 |
| UI-SIT-02 | Business premises › Stores | /stores | Retain separate khmer and english stall numbers. | Filterable list with detail drawer. Show companies, villages, store no en, store no kh. | Search, inspect, check | sit.stores: API-SIT-006–010 |
| UI-SIT-03 | Business premises › Site Addresses | /site-addresses | Block certification when either required address rendering is absent. | Filterable list with detail drawer. Show stores, line en, line kh. | Search, inspect, confirm | sit.site_addresses: API-SIT-011–015 |
| UI-SIT-04 | Business premises › Site Changes | /site-changes | Version relocation independently from the owner’s residence. | Filterable list with detail drawer. Show stores, effective on, reason. | Search, inspect, apply | sit.site_changes: API-SIT-016–020 |
| UI-SIT-05 | Business premises › Site Checks | /site-checks | Record premises findings against the inspected location version. | Filterable list with detail drawer. Show stores, outcome, checked on. | Search, inspect, complete | sit.site_checks: API-SIT-021–025 |


#### 14.2.5 M05 Application intake


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-APP-01 | Application intake › Operation Years | /operation-years | Reject overlapping submission windows for the same licence year. | Filterable list with detail drawer. Show tenants, year value, opens on, closes on. | Search, inspect, open | app.operation_years: API-APP-001–005 |
| UI-APP-02 | Application intake › Applications | /applications | Require an open year and a store belonging to the applicant. | Filterable list with detail drawer. Show customers, stores, operation years, request kind, submitted at. | Search, inspect, submit | app.applications: API-APP-006–010 |
| UI-APP-03 | Application intake › Requirements | /requirements | Version separate new and renewal checklists. | Filterable list with detail drawer. Show operation years, request kind, item code. | Search, inspect, publish | app.requirements: API-APP-011–015 |
| UI-APP-04 | Application intake › Evidence | /evidence | Bind a clean attachment to exactly one checklist position. | Filterable list with detail drawer. Show applications, requirements, object key, digest. | Search, inspect, accept | app.evidence: API-APP-016–020 |
| UI-APP-05 | Application intake › Submissions | /submissions | Capture the submitted revision and prevent subsequent edits to it. | Filterable list with detail drawer. Show applications, revision no, submitted by. | Search, inspect, freeze | app.submissions: API-APP-021–024 |


#### 14.2.6 M06 Case review


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-REV-01 | Case review › Assignments | /assignments | Allow only one active reviewer for a revision. | Filterable list with detail drawer. Show submissions, users, due on. | Search, inspect, claim | rev.assignments: API-REV-001–005 |
| UI-REV-02 | Case review › Findings | /findings | Block recommendation while any mandatory defect is open. | Filterable list with detail drawer. Show assignments, item code, severity, note. | Search, inspect, raise | rev.findings: API-REV-006–010 |
| UI-REV-03 | Case review › Corrections | /corrections | Require a response and a reviewer confirmation for each defect. | Filterable list with detail drawer. Show findings, response, resolved at. | Search, inspect, close | rev.corrections: API-REV-011–015 |
| UI-REV-04 | Case review › Recommendations | /recommendations | Bind the recommendation to the exact examined revision. | Filterable list with detail drawer. Show assignments, outcome, rationale. | Search, inspect, forward | rev.recommendations: API-REV-016–020 |
| UI-REV-05 | Case review › Decisions | /decisions | Require an independent approver and a reason for refusal. | Filterable list with detail drawer. Show recommendations, users, outcome, reason, decided at. | Search, inspect, authorize | rev.decisions: API-REV-021–024 |


#### 14.2.7 M07 Licence letters


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LIC-01 | Licence letters › Number Series | /number-series | Allocate numbers atomically within the approved series. | Filterable list with detail drawer. Show operation years, prefix, last value. | Search, inspect, reserve | lic.number_series: API-LIC-001–005 |
| UI-LIC-02 | Licence letters › Letters | /letters | Issue once per approved decision and retain the original letter number on retry. | Filterable list with detail drawer. Show decisions, customers, stores, operation years, letter no, date en, date kh, source status, description en, description kh. | Search, inspect, issue | lic.letters: API-LIC-006–010 |
| UI-LIC-03 | Licence letters › Letter Snapshots | /letter-snapshots | Freeze names, premises, dates and both descriptions together. | Filterable list with detail drawer. Show letters, payload json, digest. | Search, inspect, seal | lic.letter_snapshots: API-LIC-011–014 |
| UI-LIC-04 | Licence letters › Voids | /voids | Retain a cancelled number with its explanation and prohibit reuse. | Filterable list with detail drawer. Show letters, reason, authorized by. | Search, inspect, confirm | lic.voids: API-LIC-015–019 |
| UI-LIC-05 | Licence letters › Replacements | /replacements | Retain both letters when correcting a printed certificate. | Filterable list with detail drawer. Show letters, successor ref, reason. | Search, inspect, link | lic.replacements: API-LIC-020–024 |


#### 14.2.8 M08 Annual renewal


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-REN-01 | Annual renewal › Renewals | /renewals | Resolve the prior number to a single verified predecessor. | Filterable list with detail drawer. Show applications, letters, old letter no. | Search, inspect, link | ren.renewals: API-REN-001–005 |
| UI-REN-02 | Annual renewal › Eligibility | /eligibility | Compare predecessor owner and store before renewal. | Filterable list with detail drawer. Show renewals, result, checked at. | Search, inspect, check | ren.eligibility: API-REN-006–010 |
| UI-REN-03 | Annual renewal › Year Links | /year-links | Require the target year to follow the predecessor year chronologically. | Filterable list with detail drawer. Show renewals, operation years, previous year. | Search, inspect, validate | ren.year_links: API-REN-011–015 |
| UI-REN-04 | Annual renewal › Renewal Diffs | /renewal-diffs | Highlight every changed bilingual premises field before submission. | Filterable list with detail drawer. Show renewals, field name, prior value, proposed value. | Search, inspect, acknowledge | ren.renewal_diffs: API-REN-016–020 |
| UI-REN-05 | Annual renewal › Successions | /successions | Preserve prior coverage until the successor is issued. | Filterable list with detail drawer. Show renewals, letters, effective on. | Search, inspect, complete | ren.successions: API-REN-021–025 |


#### 14.2.9 M09 Document production


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-DOC-01 | Document production › Templates | /templates | Distinguish new requests from renewal forms by template code. | Filterable list with detail drawer. Show tenants, form kind, locale, revision no. | Search, inspect, publish | doc.templates: API-DOC-001–005 |
| UI-DOC-02 | Document production › Certificates | /certificates | Produce a certificate only from a sealed letter and approved layout. | Filterable list with detail drawer. Show letters, templates, object key, digest. | Search, inspect, render | doc.certificates: API-DOC-006–010 |
| UI-DOC-03 | Document production › Receipts | /receipts | Distinguish an acknowledgement from a payment receipt. | Filterable list with detail drawer. Show applications, receipt no, amount, currency, receipt kind. | Search, inspect, record | doc.receipts: API-DOC-011–015 |
| UI-DOC-04 | Document production › Print Jobs | /print-jobs | Restrict printing to approved versions and record copy count. | Filterable list with detail drawer. Show templates, object key, copies. | Search, inspect, release | doc.print_jobs: API-DOC-016–020 |
| UI-DOC-05 | Document production › Reprints | /reprints | Require a reason and mark duplicate copies visibly. | Filterable list with detail drawer. Show print jobs, reason, requested by. | Search, inspect, approve | doc.reprints: API-DOC-021–025 |


#### 14.2.10 M10 Monthly reporting


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-RPT-01 | Monthly reporting › Periods | /periods | Use local month boundaries with an exclusive upper limit. | Filterable list with detail drawer. Show tenants, starts on, ends on. | Search, inspect, close | rpt.periods: API-RPT-001–005 |
| UI-RPT-02 | Monthly reporting › District Totals | /district-totals | Group by the district captured at issue time. | Filterable list with detail drawer. Show periods, districts, new count, renewal count. | Search, inspect, calculate | rpt.district_totals: API-RPT-006–010 |
| UI-RPT-03 | Monthly reporting › Monthly Rows | /monthly-rows | Assign stable descending sequence by source letter id for legacy comparisons. | Filterable list with detail drawer. Show periods, letters, ordinal. | Search, inspect, rank | rpt.monthly_rows: API-RPT-011–015 |
| UI-RPT-04 | Monthly reporting › Report Runs | /report-runs | Record filters and cutoff before producing district summaries. | Filterable list with detail drawer. Show periods, filter json, as of. | Search, inspect, freeze | rpt.report_runs: API-RPT-016–020 |
| UI-RPT-05 | Monthly reporting › Exports | /exports | Expire the download grant independently of the report. | Filterable list with detail drawer. Show report runs, object key, valid until. | Search, inspect, expire | rpt.exports: API-RPT-021–025 |


#### 14.2.11 M11 Access migration


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-MIG-01 | Access migration › Batches | /batches | Recognize a previously staged access snapshot by digest. | Filterable list with detail drawer. Show tenants, file digest, captured at. | Search, inspect, stage | mig.batches: API-MIG-001–005 |
| UI-MIG-02 | Access migration › Source Rows | /source-rows | Separate zero status from a verified approval. | Filterable list with detail drawer. Show batches, table name, source key, row digest. | Search, inspect, classify | mig.source_rows: API-MIG-006–009 |
| UI-MIG-03 | Access migration › Crosswalks | /crosswalks | Namespace each source key by table before assigning uuids. | Filterable list with detail drawer. Show source rows, target id, target table. | Search, inspect, bind | mig.crosswalks: API-MIG-010–014 |
| UI-MIG-04 | Access migration › Exceptions | /exceptions | Quarantine a broken reference without inventing a customer. | Filterable list with detail drawer. Show source rows, reason, resolution. | Search, inspect, resolve | mig.exceptions: API-MIG-015–019 |
| UI-MIG-05 | Access migration › Reconciliations | /reconciliations | Balance imported and held rows for each source table. | Filterable list with detail drawer. Show batches, table name, loaded count, held count. | Search, inspect, signoff | mig.reconciliations: API-MIG-020–024 |


#### 14.2.12 M12 Oversight and retention


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-AUD-01 | Oversight and retention › Events | /events | Correlate a letter issue with decision and actor without logging national numbers. | Filterable list with detail drawer. Show tenants, actor ref, event type, object ref, occurred at. | Search, inspect, verify | aud.events: API-AUD-001–004 |
| UI-AUD-02 | Oversight and retention › Access Reviews | /access-reviews | Flag grants retained after a division transfer. | Filterable list with detail drawer. Show users, reviewer ref, outcome. | Search, inspect, complete | aud.access_reviews: API-AUD-005–009 |
| UI-AUD-03 | Oversight and retention › Holds | /holds | Prevent disposal during an active records hold. | Filterable list with detail drawer. Show letters, reason, starts on. | Search, inspect, place | aud.holds: API-AUD-010–014 |
| UI-AUD-04 | Oversight and retention › Retention Rules | /retention-rules | Disable automatic deletion until a retention schedule is approved. | Filterable list with detail drawer. Show tenants, record kind, duration days. | Search, inspect, publish | aud.retention_rules: API-AUD-015–019 |
| UI-AUD-05 | Oversight and retention › Disposals | /disposals | Recheck active holds immediately before removal. | Filterable list with detail drawer. Show retention rules, object ref, authorized by. | Search, inspect, confirm | aud.disposals: API-AUD-020–023 |


#### 14.2.13 M13 Jurisdiction policies


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-JUR-01 | Jurisdiction policies › Jurisdictions | /jurisdictions | Bind each office to one jurisdiction, reporting time zone and licensing authority. | Scope and revision header. Show tenants, country code, zone id, office ref. | Activate both and search from the first office. Show the recorded outcome. | jur.jurisdictions: API-JUR-001–005 |
| UI-JUR-02 | Jurisdiction policies › Policy versions | /policy-versions | Require independent approval and a nonoverlapping half-open effective interval for each policy version. | Scope and revision header. Show jurisdictions, effective at, ends at, approver id, evidence ref, version no. | Publish version 2 and resolve the policy at the boundary. Show the recorded outcome. | jur.policy_versions: API-JUR-006–010 |
| UI-JUR-03 | Jurisdiction policies › Licence classes | /licence-classes | Resolve permitted activities, required evidence and renewal window from the selected licence class. | Scope and revision header. Show policy versions, class code, valid months, renewal days, document set. | Try renewal on 30 November and 1 December local time. Show the recorded outcome. | jur.licence_classes: API-JUR-011–015 |
| UI-JUR-04 | Jurisdiction policies › Territories | /territories | Support variable-depth administrative trees with a designated reporting level. | Scope and revision header. Show jurisdictions, parent id, level no, local code, localized labels. | Enter one complete premises address in each profile. Show the recorded outcome. | jur.territories: API-JUR-016–020 |
| UI-JUR-05 | Jurisdiction policies › Case policies | /case-policies | Recheck policy validity when a pending application reaches decision or issue. | Scope and revision header. Show applications, licence classes, policy versions, decision basis, issue basis. | Request issuance after the new policy takes effect. Show the recorded outcome. | jur.case_policies: API-JUR-021–025 |


#### 14.2.14 M14 Languages and formats


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LOC-01 | Languages and formats › Locale packs | /locale-packs | Validate an ordered interface fallback chain without loops and preserve draft values across language changes. | Scope and revision header. Show jurisdictions, language tag, direction, revision no, fallback tag. | Open a saved draft and switch to ar with one untranslated help label. Show the recorded outcome. | loc.locale_packs: API-LOC-001–005 |
| UI-LOC-02 | Languages and formats › Name forms | /name-forms | Store the verified full legal spelling for each applicable language without requiring two name parts. | Scope and revision header. Show customers, language tag, display name, script code, verified by. | Verify the name and preview a new application. Show the recorded outcome. | loc.name_forms: API-LOC-006–010 |
| UI-LOC-03 | Languages and formats › Format profiles | /format-profiles | Derive display dates from a civil date without moving the legal day when the viewer changes time zone. | Scope and revision header. Show jurisdictions, calendar code, date pattern, numbering system, first weekday. | Open the certificate from two browser time zones. Show the recorded outcome. | loc.format_profiles: API-LOC-011–015 |
| UI-LOC-04 | Languages and formats › Currency rules | /currency-rules | Quantize optional payment receipts on the server under the active currency rule. | Scope and revision header. Show jurisdictions, currency code, fraction digits, rounding mode, effective at. | Record the synthetic decimal amount 10.1250 in the test ledger adapter. Show the recorded outcome. | loc.currency_rules: API-LOC-016–020 |
| UI-LOC-05 | Languages and formats › Template reviews | /template-reviews | Require an approved proof for each mandatory document language and variant. | Scope and revision header. Show templates, locale packs, font digest, proof ref, reviewer id. | Attempt to release the bilingual renewal template. Show the recorded outcome. | loc.template_reviews: API-LOC-021–025 |


#### 14.2.15 M15 Privacy and data governance


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-GOV-01 | Privacy and data governance › Data policies | /data-policies | Associate each collected field with an approved purpose, role scope and retention trigger. | Scope and revision header. Show jurisdictions, purpose code, field scope, duration days, basis ref. | Publish the field list and inspect the intake schema. Show the recorded outcome. | gov.data_policies: API-GOV-001–005 |
| UI-GOV-02 | Privacy and data governance › Residency rules | /residency-rules | Apply approved location restrictions to primary storage, object copies, logs, queues and backups. | Scope and revision header. Show jurisdictions, dataset type, allowed regions, provider ref. | Route one case backup to R2 during a recovery test. Show the recorded outcome. | gov.residency_rules: API-GOV-006–010 |
| UI-GOV-03 | Privacy and data governance › Privacy cases | /privacy-cases | Verify the requester and compute the review deadline using the approved local calendar. | Scope and revision header. Show customers, request type, verified at, deadline at, decision ref. | Open a verified request that Friday and count from the next business day. Show the recorded outcome. | gov.privacy_cases: API-GOV-011–015 |
| UI-GOV-04 | Privacy and data governance › Disclosures | /disclosures | Release only fields approved for the verified recipient through a short-lived grant. | Scope and revision header. Show privacy cases, purpose code, recipient ref, manifest digest, expires at. | Build the applicant copy and inspect the field manifest. Show the recorded outcome. | gov.disclosures: API-GOV-016–019 |
| UI-GOV-05 | Privacy and data governance › Erasure jobs | /erasure-jobs | Recheck the retention trigger and active holds immediately before deleting eligible personal data. | Scope and revision header. Show privacy cases, holds, scheduled at, outcome, proof ref. | Execute the approved job and compare the deletion manifest. Show the recorded outcome. | gov.erasure_jobs: API-GOV-020–024 |


#### 14.2.16 M16 Enterprise operations


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-OPS-01 | Enterprise operations › Identity providers | /identity-providers | Map a verified enterprise identity to an authority by provider and stable subject. | Scope and revision header. Show tenants, issuer, client ref, allowed groups, enabled at. | Sign in through the second provider with no approved membership. Show the recorded outcome. | ops.identity_providers: API-OPS-001–005 |
| UI-OPS-02 | Enterprise operations › Provisioning events | /provisioning-events | Disable departed staff and terminate all sessions within the agreed revocation interval. | Scope and revision header. Show identity providers, users, external ref, event seq, received at. | Apply a suspension event and poll both sessions and the export grant. Show the recorded outcome. | ops.provisioning_events: API-OPS-006–009 |
| UI-OPS-03 | Enterprise operations › Service sites | /service-sites | Confirm residency eligibility and fence the previous writer before enabling a standby. | Scope and revision header. Show residency rules, region code, site role, health at, fence epoch. | Try to promote both during a simulated partition. Show the recorded outcome. | ops.service_sites: API-OPS-010–014 |
| UI-OPS-04 | Enterprise operations › Recovery runs | /recovery-runs | Compare restored decisions, sealed payloads and series high-water values before reopening. | Scope and revision header. Show service sites, started at, restored at, checkpoint ref, evidence ref. | Run the reconciliation gate before enabling writes. Show the recorded outcome. | ops.recovery_runs: API-OPS-015–018 |
| UI-OPS-05 | Enterprise operations › Incident records | /incident-records | Route service or privacy incidents to named responders under the authority response plan. | Scope and revision header. Show tenants, severity, detected at, owner ref, review due at. | Open the incident and inspect the responder timeline. Show the recorded outcome. | ops.incident_records: API-OPS-019–023 |


#### 14.2.17 Authentication


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-AUT-01 | Login | /login | Start a staff session | Username, password, second factor, language | Sign in | iam.sessions: API-IAM-026 |


### 14.3 Screen Inventory and Application Sitemap

The application has 81 screens. Routes are prefixed by the locale (`/en`, `/km`). Detail routes follow `/<list route>/[id]` and creation routes `/<list route>/new`.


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


### 14.4 UI and API Mapping

Every functional requirement that has a user interface is mapped to its screens; requirements without a screen are backend-only behaviours (listed in Appendix N). Each screen action invokes the endpoints listed for that screen in Section 14.2, and each endpoint carries the permission code shown in Section 15.


| Screen ID | Functional requirements implemented | Endpoints (count) |
|---|---|---|
| UI-IAM-01 | FR-001, FR-002 | 5 |
| UI-IAM-02 | FR-003, FR-004 | 5 |
| UI-IAM-03 | FR-005, FR-006 | 5 |
| UI-IAM-04 | FR-007, FR-008 | 5 |
| UI-IAM-05 | FR-009, FR-010 | 7 |
| UI-GEO-01 | FR-011, FR-012 | 5 |
| UI-GEO-02 | FR-013, FR-014 | 5 |
| UI-GEO-03 | FR-015, FR-016 | 5 |
| UI-GEO-04 | FR-017, FR-018 | 5 |
| UI-GEO-05 | FR-019, FR-020 | 5 |
| UI-CUS-01 | FR-021, FR-022 | 5 |
| UI-CUS-02 | FR-023, FR-024 | 5 |
| UI-CUS-03 | FR-025, FR-026 | 5 |
| UI-CUS-04 | FR-027, FR-028 | 5 |
| UI-CUS-05 | FR-029, FR-030 | 5 |
| UI-SIT-01 | FR-031, FR-032 | 5 |
| UI-SIT-02 | FR-033, FR-034 | 5 |
| UI-SIT-03 | FR-035, FR-036 | 5 |
| UI-SIT-04 | FR-037, FR-038 | 5 |
| UI-SIT-05 | FR-039, FR-040 | 5 |
| UI-APP-01 | FR-041, FR-042 | 5 |
| UI-APP-02 | FR-043, FR-044 | 5 |
| UI-APP-03 | FR-045, FR-046 | 5 |
| UI-APP-04 | FR-047, FR-048 | 5 |
| UI-APP-05 | FR-049, FR-050 | 4 |
| UI-REV-01 | FR-051, FR-052 | 5 |
| UI-REV-02 | FR-053, FR-054 | 5 |
| UI-REV-03 | FR-055, FR-056 | 5 |
| UI-REV-04 | FR-057, FR-058 | 5 |
| UI-REV-05 | FR-059, FR-060 | 4 |
| UI-LIC-01 | FR-061, FR-062 | 5 |
| UI-LIC-02 | FR-063, FR-064 | 5 |
| UI-LIC-03 | FR-065, FR-066 | 4 |
| UI-LIC-04 | FR-067, FR-068 | 5 |
| UI-LIC-05 | FR-069, FR-070 | 5 |
| UI-REN-01 | FR-071, FR-072 | 5 |
| UI-REN-02 | FR-073, FR-074 | 5 |
| UI-REN-03 | FR-075, FR-076 | 5 |
| UI-REN-04 | FR-077, FR-078 | 5 |
| UI-REN-05 | FR-079, FR-080 | 5 |
| UI-DOC-01 | FR-081, FR-082 | 5 |
| UI-DOC-02 | FR-083, FR-084 | 5 |
| UI-DOC-03 | FR-085, FR-086 | 5 |
| UI-DOC-04 | FR-087, FR-088 | 5 |
| UI-DOC-05 | FR-089, FR-090 | 5 |
| UI-RPT-01 | FR-091, FR-092 | 5 |
| UI-RPT-02 | FR-093, FR-094 | 5 |
| UI-RPT-03 | FR-095, FR-096 | 5 |
| UI-RPT-04 | FR-097, FR-098 | 5 |
| UI-RPT-05 | FR-099, FR-100 | 5 |
| UI-MIG-01 | FR-101, FR-102 | 5 |
| UI-MIG-02 | FR-103, FR-104 | 4 |
| UI-MIG-03 | FR-105, FR-106 | 5 |
| UI-MIG-04 | FR-107, FR-108 | 5 |
| UI-MIG-05 | FR-109, FR-110 | 5 |
| UI-AUD-01 | FR-111, FR-112 | 4 |
| UI-AUD-02 | FR-113, FR-114 | 5 |
| UI-AUD-03 | FR-115, FR-116 | 5 |
| UI-AUD-04 | FR-117, FR-118 | 5 |
| UI-AUD-05 | FR-119, FR-120 | 4 |
| UI-AUT-01 | — | 1 |
| UI-JUR-01 | FR-121, FR-122 | 5 |
| UI-JUR-02 | FR-123, FR-124 | 5 |
| UI-JUR-03 | FR-125, FR-126 | 5 |
| UI-JUR-04 | FR-127, FR-128 | 5 |
| UI-JUR-05 | FR-129, FR-130 | 5 |
| UI-LOC-01 | FR-131, FR-132 | 5 |
| UI-LOC-02 | FR-133, FR-134 | 5 |
| UI-LOC-03 | FR-135, FR-136 | 5 |
| UI-LOC-04 | FR-137, FR-138 | 5 |
| UI-LOC-05 | FR-139, FR-140 | 5 |
| UI-GOV-01 | FR-141, FR-142 | 5 |
| UI-GOV-02 | FR-143, FR-144 | 5 |
| UI-GOV-03 | FR-145, FR-146 | 5 |
| UI-GOV-04 | FR-147, FR-148 | 4 |
| UI-GOV-05 | FR-149, FR-150 | 5 |
| UI-OPS-01 | FR-151, FR-152 | 5 |
| UI-OPS-02 | FR-153, FR-154 | 4 |
| UI-OPS-03 | FR-155, FR-156 | 5 |
| UI-OPS-04 | FR-157, FR-158 | 4 |
| UI-OPS-05 | FR-159, FR-160 | 5 |

<a id="section-15"></a>


# 15. API Specifications

**15.1 Service conventions**

Use JSON over HTTPS with bearer JWTs. Send Idempotency-Key for issuance and all retriable writes. Bind keys to authority, actor, operation and payload hash. Reuse with different content returns 409. Server-owned records accept creates only from the responsible service.


### 15.2 M01 Staff access Endpoints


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


### 15.3 M02 Administrative geography Endpoints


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


### 15.4 M03 Applicant register Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-CUS-001 | GET | /api/v1/customers | List customers (paged, filtered, sorted, scoped). | cus.customers:V | Query: page, page_size, sort, filter, q → 200 Page[CustomerListItem]; 401/403/422. |
| API-CUS-002 | POST | /api/v1/customers | Create customers (draft for documents). | cus.customers:C | CustomerCreate → 201 CustomerRead; 409 DUPLICATE_*, 422. |
| API-CUS-003 | GET | /api/v1/customers/{id} | Get one customers with lines and links. | cus.customers:V | → 200 CustomerRead; 404. |
| API-CUS-004 | PATCH | /api/v1/customers/{id} | Update customers (draft/editable fields only). | cus.customers:U | CustomerUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-005 | POST | /api/v1/customers/{id}/check | Check action on customers. | cus.customers:M | CheckRequest (row_version, parameters) → 200 CustomerRead; 409 INVALID_STATE, 422. |
| API-CUS-006 | GET | /api/v1/identities | List identities (paged, filtered, sorted, scoped). | cus.identities:V | Query: page, page_size, sort, filter, q → 200 Page[IdentitieListItem]; 401/403/422. |
| API-CUS-007 | POST | /api/v1/identities | Create identities (draft for documents). | cus.identities:C | IdentitieCreate → 201 IdentitieRead; 409 DUPLICATE_*, 422. |
| API-CUS-008 | GET | /api/v1/identities/{id} | Get one identities with lines and links. | cus.identities:V | → 200 IdentitieRead; 404. |
| API-CUS-009 | PATCH | /api/v1/identities/{id} | Update identities (draft/editable fields only). | cus.identities:U | IdentitieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-010 | POST | /api/v1/identities/{id}/match | Match action on identities. | cus.identities:M | MatchRequest (row_version, parameters) → 200 IdentitieRead; 409 INVALID_STATE, 422. |
| API-CUS-011 | GET | /api/v1/addresses | List addresses (paged, filtered, sorted, scoped). | cus.addresses:V | Query: page, page_size, sort, filter, q → 200 Page[AddresseListItem]; 401/403/422. |
| API-CUS-012 | POST | /api/v1/addresses | Create addresses (draft for documents). | cus.addresses:C | AddresseCreate → 201 AddresseRead; 409 DUPLICATE_*, 422. |
| API-CUS-013 | GET | /api/v1/addresses/{id} | Get one addresses with lines and links. | cus.addresses:V | → 200 AddresseRead; 404. |
| API-CUS-014 | PATCH | /api/v1/addresses/{id} | Update addresses (draft/editable fields only). | cus.addresses:U | AddresseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-015 | POST | /api/v1/addresses/{id}/confirm | Confirm action on addresses. | cus.addresses:M | ConfirmRequest (row_version, parameters) → 200 AddresseRead; 409 INVALID_STATE, 422. |
| API-CUS-016 | GET | /api/v1/aliases | List aliases (paged, filtered, sorted, scoped). | cus.aliases:V | Query: page, page_size, sort, filter, q → 200 Page[AliaseListItem]; 401/403/422. |
| API-CUS-017 | POST | /api/v1/aliases | Create aliases (draft for documents). | cus.aliases:C | AliaseCreate → 201 AliaseRead; 409 DUPLICATE_*, 422. |
| API-CUS-018 | GET | /api/v1/aliases/{id} | Get one aliases with lines and links. | cus.aliases:V | → 200 AliaseRead; 404. |
| API-CUS-019 | PATCH | /api/v1/aliases/{id} | Update aliases (draft/editable fields only). | cus.aliases:U | AliaseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-020 | POST | /api/v1/aliases/{id}/index | Index action on aliases. | cus.aliases:M | IndexRequest (row_version, parameters) → 200 AliaseRead; 409 INVALID_STATE, 422. |
| API-CUS-021 | GET | /api/v1/duplicate-cases | List duplicate cases (paged, filtered, sorted, scoped). | cus.duplicate_cases:V | Query: page, page_size, sort, filter, q → 200 Page[DuplicateCaseListItem]; 401/403/422. |
| API-CUS-022 | POST | /api/v1/duplicate-cases | Create duplicate cases (draft for documents). | cus.duplicate_cases:C | DuplicateCaseCreate → 201 DuplicateCaseRead; 409 DUPLICATE_*, 422. |
| API-CUS-023 | GET | /api/v1/duplicate-cases/{id} | Get one duplicate cases with lines and links. | cus.duplicate_cases:V | → 200 DuplicateCaseRead; 404. |
| API-CUS-024 | PATCH | /api/v1/duplicate-cases/{id} | Update duplicate cases (draft/editable fields only). | cus.duplicate_cases:U | DuplicateCaseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-CUS-025 | POST | /api/v1/duplicate-cases/{id}/resolve | Resolve action on duplicate cases. | cus.duplicate_cases:M | ResolveRequest (row_version, parameters) → 200 DuplicateCaseRead; 409 INVALID_STATE, 422. |


### 15.5 M04 Business premises Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-SIT-001 | GET | /api/v1/companies | List companies (paged, filtered, sorted, scoped). | sit.companies:V | Query: page, page_size, sort, filter, q → 200 Page[CompanieListItem]; 401/403/422. |
| API-SIT-002 | POST | /api/v1/companies | Create companies (draft for documents). | sit.companies:C | CompanieCreate → 201 CompanieRead; 409 DUPLICATE_*, 422. |
| API-SIT-003 | GET | /api/v1/companies/{id} | Get one companies with lines and links. | sit.companies:V | → 200 CompanieRead; 404. |
| API-SIT-004 | PATCH | /api/v1/companies/{id} | Update companies (draft/editable fields only). | sit.companies:U | CompanieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-005 | POST | /api/v1/companies/{id}/verify | Verify action on companies. | sit.companies:M | VerifyRequest (row_version, parameters) → 200 CompanieRead; 409 INVALID_STATE, 422. |
| API-SIT-006 | GET | /api/v1/stores | List stores (paged, filtered, sorted, scoped). | sit.stores:V | Query: page, page_size, sort, filter, q → 200 Page[StoreListItem]; 401/403/422. |
| API-SIT-007 | POST | /api/v1/stores | Create stores (draft for documents). | sit.stores:C | StoreCreate → 201 StoreRead; 409 DUPLICATE_*, 422. |
| API-SIT-008 | GET | /api/v1/stores/{id} | Get one stores with lines and links. | sit.stores:V | → 200 StoreRead; 404. |
| API-SIT-009 | PATCH | /api/v1/stores/{id} | Update stores (draft/editable fields only). | sit.stores:U | StoreUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-010 | POST | /api/v1/stores/{id}/check | Check action on stores. | sit.stores:M | CheckRequest (row_version, parameters) → 200 StoreRead; 409 INVALID_STATE, 422. |
| API-SIT-011 | GET | /api/v1/site-addresses | List site addresses (paged, filtered, sorted, scoped). | sit.site_addresses:V | Query: page, page_size, sort, filter, q → 200 Page[SiteAddresseListItem]; 401/403/422. |
| API-SIT-012 | POST | /api/v1/site-addresses | Create site addresses (draft for documents). | sit.site_addresses:C | SiteAddresseCreate → 201 SiteAddresseRead; 409 DUPLICATE_*, 422. |
| API-SIT-013 | GET | /api/v1/site-addresses/{id} | Get one site addresses with lines and links. | sit.site_addresses:V | → 200 SiteAddresseRead; 404. |
| API-SIT-014 | PATCH | /api/v1/site-addresses/{id} | Update site addresses (draft/editable fields only). | sit.site_addresses:U | SiteAddresseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-015 | POST | /api/v1/site-addresses/{id}/confirm | Confirm action on site addresses. | sit.site_addresses:M | ConfirmRequest (row_version, parameters) → 200 SiteAddresseRead; 409 INVALID_STATE, 422. |
| API-SIT-016 | GET | /api/v1/site-changes | List site changes (paged, filtered, sorted, scoped). | sit.site_changes:V | Query: page, page_size, sort, filter, q → 200 Page[SiteChangeListItem]; 401/403/422. |
| API-SIT-017 | POST | /api/v1/site-changes | Create site changes (draft for documents). | sit.site_changes:C | SiteChangeCreate → 201 SiteChangeRead; 409 DUPLICATE_*, 422. |
| API-SIT-018 | GET | /api/v1/site-changes/{id} | Get one site changes with lines and links. | sit.site_changes:V | → 200 SiteChangeRead; 404. |
| API-SIT-019 | PATCH | /api/v1/site-changes/{id} | Update site changes (draft/editable fields only). | sit.site_changes:U | SiteChangeUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-020 | POST | /api/v1/site-changes/{id}/apply | Apply action on site changes. | sit.site_changes:M | ApplyRequest (row_version, parameters) → 200 SiteChangeRead; 409 INVALID_STATE, 422. |
| API-SIT-021 | GET | /api/v1/site-checks | List site checks (paged, filtered, sorted, scoped). | sit.site_checks:V | Query: page, page_size, sort, filter, q → 200 Page[SiteCheckListItem]; 401/403/422. |
| API-SIT-022 | POST | /api/v1/site-checks | Create site checks (draft for documents). | sit.site_checks:C | SiteCheckCreate → 201 SiteCheckRead; 409 DUPLICATE_*, 422. |
| API-SIT-023 | GET | /api/v1/site-checks/{id} | Get one site checks with lines and links. | sit.site_checks:V | → 200 SiteCheckRead; 404. |
| API-SIT-024 | PATCH | /api/v1/site-checks/{id} | Update site checks (draft/editable fields only). | sit.site_checks:U | SiteCheckUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-SIT-025 | POST | /api/v1/site-checks/{id}/complete | Complete action on site checks. | sit.site_checks:M | CompleteRequest (row_version, parameters) → 200 SiteCheckRead; 409 INVALID_STATE, 422. |


### 15.6 M05 Application intake Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-APP-001 | GET | /api/v1/operation-years | List operation years (paged, filtered, sorted, scoped). | app.operation_years:V | Query: page, page_size, sort, filter, q → 200 Page[OperationYearListItem]; 401/403/422. |
| API-APP-002 | POST | /api/v1/operation-years | Create operation years (draft for documents). | app.operation_years:C | OperationYearCreate → 201 OperationYearRead; 409 DUPLICATE_*, 422. |
| API-APP-003 | GET | /api/v1/operation-years/{id} | Get one operation years with lines and links. | app.operation_years:V | → 200 OperationYearRead; 404. |
| API-APP-004 | PATCH | /api/v1/operation-years/{id} | Update operation years (draft/editable fields only). | app.operation_years:U | OperationYearUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-005 | POST | /api/v1/operation-years/{id}/open | Open action on operation years. | app.operation_years:M | OpenRequest (row_version, parameters) → 200 OperationYearRead; 409 INVALID_STATE, 422. |
| API-APP-006 | GET | /api/v1/applications | List applications (paged, filtered, sorted, scoped). | app.applications:V | Query: page, page_size, sort, filter, q → 200 Page[ApplicationListItem]; 401/403/422. |
| API-APP-007 | POST | /api/v1/applications | Create applications (draft for documents). | app.applications:C | ApplicationCreate → 201 ApplicationRead; 409 DUPLICATE_*, 422. |
| API-APP-008 | GET | /api/v1/applications/{id} | Get one applications with lines and links. | app.applications:V | → 200 ApplicationRead; 404. |
| API-APP-009 | PATCH | /api/v1/applications/{id} | Update applications (draft/editable fields only). | app.applications:U | ApplicationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-010 | POST | /api/v1/applications/{id}/submit | Submit action on applications. | app.applications:M | SubmitRequest (row_version, parameters) → 200 ApplicationRead; 409 INVALID_STATE, 422. |
| API-APP-011 | GET | /api/v1/requirements | List requirements (paged, filtered, sorted, scoped). | app.requirements:V | Query: page, page_size, sort, filter, q → 200 Page[RequirementListItem]; 401/403/422. |
| API-APP-012 | POST | /api/v1/requirements | Create requirements (draft for documents). | app.requirements:C | RequirementCreate → 201 RequirementRead; 409 DUPLICATE_*, 422. |
| API-APP-013 | GET | /api/v1/requirements/{id} | Get one requirements with lines and links. | app.requirements:V | → 200 RequirementRead; 404. |
| API-APP-014 | PATCH | /api/v1/requirements/{id} | Update requirements (draft/editable fields only). | app.requirements:U | RequirementUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-015 | POST | /api/v1/requirements/{id}/publish | Publish action on requirements. | app.requirements:M | PublishRequest (row_version, parameters) → 200 RequirementRead; 409 INVALID_STATE, 422. |
| API-APP-016 | GET | /api/v1/evidence | List evidence (paged, filtered, sorted, scoped). | app.evidence:V | Query: page, page_size, sort, filter, q → 200 Page[EvidenceListItem]; 401/403/422. |
| API-APP-017 | POST | /api/v1/evidence | Create evidence (draft for documents). | app.evidence:C | EvidenceCreate → 201 EvidenceRead; 409 DUPLICATE_*, 422. |
| API-APP-018 | GET | /api/v1/evidence/{id} | Get one evidence with lines and links. | app.evidence:V | → 200 EvidenceRead; 404. |
| API-APP-019 | PATCH | /api/v1/evidence/{id} | Update evidence (draft/editable fields only). | app.evidence:U | EvidenceUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-APP-020 | POST | /api/v1/evidence/{id}/accept | Accept action on evidence. | app.evidence:M | AcceptRequest (row_version, parameters) → 200 EvidenceRead; 409 INVALID_STATE, 422. |
| API-APP-021 | GET | /api/v1/submissions | List submissions (paged, filtered, sorted, scoped). | app.submissions:V | Query: page, page_size, sort, filter, q → 200 Page[SubmissionListItem]; 401/403/422. |
| API-APP-022 | POST | /api/v1/submissions | Create submissions (draft for documents). | app.submissions:C | SubmissionCreate → 201 SubmissionRead; 409 DUPLICATE_*, 422. |
| API-APP-023 | GET | /api/v1/submissions/{id} | Get one submissions with lines and links. | app.submissions:V | → 200 SubmissionRead; 404. |
| API-APP-024 | POST | /api/v1/submissions/{id}/freeze | Freeze action on submissions. | app.submissions:M | FreezeRequest (row_version, parameters) → 200 SubmissionRead; 409 INVALID_STATE, 422. |


### 15.7 M06 Case review Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-REV-001 | GET | /api/v1/assignments | List assignments (paged, filtered, sorted, scoped). | rev.assignments:V | Query: page, page_size, sort, filter, q → 200 Page[AssignmentListItem]; 401/403/422. |
| API-REV-002 | POST | /api/v1/assignments | Create assignments (draft for documents). | rev.assignments:C | AssignmentCreate → 201 AssignmentRead; 409 DUPLICATE_*, 422. |
| API-REV-003 | GET | /api/v1/assignments/{id} | Get one assignments with lines and links. | rev.assignments:V | → 200 AssignmentRead; 404. |
| API-REV-004 | PATCH | /api/v1/assignments/{id} | Update assignments (draft/editable fields only). | rev.assignments:U | AssignmentUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-005 | POST | /api/v1/assignments/{id}/claim | Claim action on assignments. | rev.assignments:M | ClaimRequest (row_version, parameters) → 200 AssignmentRead; 409 INVALID_STATE, 422. |
| API-REV-006 | GET | /api/v1/findings | List findings (paged, filtered, sorted, scoped). | rev.findings:V | Query: page, page_size, sort, filter, q → 200 Page[FindingListItem]; 401/403/422. |
| API-REV-007 | POST | /api/v1/findings | Create findings (draft for documents). | rev.findings:C | FindingCreate → 201 FindingRead; 409 DUPLICATE_*, 422. |
| API-REV-008 | GET | /api/v1/findings/{id} | Get one findings with lines and links. | rev.findings:V | → 200 FindingRead; 404. |
| API-REV-009 | PATCH | /api/v1/findings/{id} | Update findings (draft/editable fields only). | rev.findings:U | FindingUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-010 | POST | /api/v1/findings/{id}/raise | Raise action on findings. | rev.findings:M | RaiseRequest (row_version, parameters) → 200 FindingRead; 409 INVALID_STATE, 422. |
| API-REV-011 | GET | /api/v1/corrections | List corrections (paged, filtered, sorted, scoped). | rev.corrections:V | Query: page, page_size, sort, filter, q → 200 Page[CorrectionListItem]; 401/403/422. |
| API-REV-012 | POST | /api/v1/corrections | Create corrections (draft for documents). | rev.corrections:C | CorrectionCreate → 201 CorrectionRead; 409 DUPLICATE_*, 422. |
| API-REV-013 | GET | /api/v1/corrections/{id} | Get one corrections with lines and links. | rev.corrections:V | → 200 CorrectionRead; 404. |
| API-REV-014 | PATCH | /api/v1/corrections/{id} | Update corrections (draft/editable fields only). | rev.corrections:U | CorrectionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-015 | POST | /api/v1/corrections/{id}/close | Close action on corrections. | rev.corrections:M | CloseRequest (row_version, parameters) → 200 CorrectionRead; 409 INVALID_STATE, 422. |
| API-REV-016 | GET | /api/v1/recommendations | List recommendations (paged, filtered, sorted, scoped). | rev.recommendations:V | Query: page, page_size, sort, filter, q → 200 Page[RecommendationListItem]; 401/403/422. |
| API-REV-017 | POST | /api/v1/recommendations | Create recommendations (draft for documents). | rev.recommendations:C | RecommendationCreate → 201 RecommendationRead; 409 DUPLICATE_*, 422. |
| API-REV-018 | GET | /api/v1/recommendations/{id} | Get one recommendations with lines and links. | rev.recommendations:V | → 200 RecommendationRead; 404. |
| API-REV-019 | PATCH | /api/v1/recommendations/{id} | Update recommendations (draft/editable fields only). | rev.recommendations:U | RecommendationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REV-020 | POST | /api/v1/recommendations/{id}/forward | Forward action on recommendations. | rev.recommendations:M | ForwardRequest (row_version, parameters) → 200 RecommendationRead; 409 INVALID_STATE, 422. |
| API-REV-021 | GET | /api/v1/decisions | List decisions (paged, filtered, sorted, scoped). | rev.decisions:V | Query: page, page_size, sort, filter, q → 200 Page[DecisionListItem]; 401/403/422. |
| API-REV-022 | POST | /api/v1/decisions | Create decisions (draft for documents). | rev.decisions:C | DecisionCreate → 201 DecisionRead; 409 DUPLICATE_*, 422. |
| API-REV-023 | GET | /api/v1/decisions/{id} | Get one decisions with lines and links. | rev.decisions:V | → 200 DecisionRead; 404. |
| API-REV-024 | POST | /api/v1/decisions/{id}/authorize | Authorize action on decisions. | rev.decisions:A | AuthorizeRequest (row_version, reason) → 200 DecisionRead; 409 INVALID_STATE, 422. |


### 15.8 M07 Licence letters Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LIC-001 | GET | /api/v1/number-series | List number series (paged, filtered, sorted, scoped). | lic.number_series:V | Query: page, page_size, sort, filter, q → 200 Page[NumberSerieListItem]; 401/403/422. |
| API-LIC-002 | POST | /api/v1/number-series | Create number series (draft for documents). | lic.number_series:C | NumberSerieCreate → 201 NumberSerieRead; 409 DUPLICATE_*, 422. |
| API-LIC-003 | GET | /api/v1/number-series/{id} | Get one number series with lines and links. | lic.number_series:V | → 200 NumberSerieRead; 404. |
| API-LIC-004 | PATCH | /api/v1/number-series/{id} | Update number series (draft/editable fields only). | lic.number_series:U | NumberSerieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-005 | POST | /api/v1/number-series/{id}/reserve | Reserve action on number series. | lic.number_series:M | ReserveRequest (row_version, parameters) → 200 NumberSerieRead; 409 INVALID_STATE, 422. |
| API-LIC-006 | GET | /api/v1/letters | List letters (paged, filtered, sorted, scoped). | lic.letters:V | Query: page, page_size, sort, filter, q → 200 Page[LetterListItem]; 401/403/422. |
| API-LIC-007 | POST | /api/v1/letters | Create letters (draft for documents). | lic.letters:C | LetterCreate → 201 LetterRead; 409 DUPLICATE_*, 422. |
| API-LIC-008 | GET | /api/v1/letters/{id} | Get one letters with lines and links. | lic.letters:V | → 200 LetterRead; 404. |
| API-LIC-009 | PATCH | /api/v1/letters/{id} | Update letters (draft/editable fields only). | lic.letters:U | LetterUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-010 | POST | /api/v1/letters/{id}/issue | Issue action on letters. | lic.letters:M | IssueRequest (row_version, parameters) → 200 LetterRead; 409 INVALID_STATE, 422. |
| API-LIC-011 | GET | /api/v1/letter-snapshots | List letter snapshots (paged, filtered, sorted, scoped). | lic.letter_snapshots:V | Query: page, page_size, sort, filter, q → 200 Page[LetterSnapshotListItem]; 401/403/422. |
| API-LIC-012 | POST | /api/v1/letter-snapshots | Create letter snapshots (draft for documents). | lic.letter_snapshots:C | LetterSnapshotCreate → 201 LetterSnapshotRead; 409 DUPLICATE_*, 422. |
| API-LIC-013 | GET | /api/v1/letter-snapshots/{id} | Get one letter snapshots with lines and links. | lic.letter_snapshots:V | → 200 LetterSnapshotRead; 404. |
| API-LIC-014 | POST | /api/v1/letter-snapshots/{id}/seal | Seal action on letter snapshots. | lic.letter_snapshots:M | SealRequest (row_version, parameters) → 200 LetterSnapshotRead; 409 INVALID_STATE, 422. |
| API-LIC-015 | GET | /api/v1/voids | List voids (paged, filtered, sorted, scoped). | lic.voids:V | Query: page, page_size, sort, filter, q → 200 Page[VoidListItem]; 401/403/422. |
| API-LIC-016 | POST | /api/v1/voids | Create voids (draft for documents). | lic.voids:C | VoidCreate → 201 VoidRead; 409 DUPLICATE_*, 422. |
| API-LIC-017 | GET | /api/v1/voids/{id} | Get one voids with lines and links. | lic.voids:V | → 200 VoidRead; 404. |
| API-LIC-018 | PATCH | /api/v1/voids/{id} | Update voids (draft/editable fields only). | lic.voids:U | VoidUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-019 | POST | /api/v1/voids/{id}/confirm | Confirm action on voids. | lic.voids:M | ConfirmRequest (row_version, parameters) → 200 VoidRead; 409 INVALID_STATE, 422. |
| API-LIC-020 | GET | /api/v1/replacements | List replacements (paged, filtered, sorted, scoped). | lic.replacements:V | Query: page, page_size, sort, filter, q → 200 Page[ReplacementListItem]; 401/403/422. |
| API-LIC-021 | POST | /api/v1/replacements | Create replacements (draft for documents). | lic.replacements:C | ReplacementCreate → 201 ReplacementRead; 409 DUPLICATE_*, 422. |
| API-LIC-022 | GET | /api/v1/replacements/{id} | Get one replacements with lines and links. | lic.replacements:V | → 200 ReplacementRead; 404. |
| API-LIC-023 | PATCH | /api/v1/replacements/{id} | Update replacements (draft/editable fields only). | lic.replacements:U | ReplacementUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-LIC-024 | POST | /api/v1/replacements/{id}/link | Link action on replacements. | lic.replacements:M | LinkRequest (row_version, parameters) → 200 ReplacementRead; 409 INVALID_STATE, 422. |


### 15.9 M08 Annual renewal Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-REN-001 | GET | /api/v1/renewals | List renewals (paged, filtered, sorted, scoped). | ren.renewals:V | Query: page, page_size, sort, filter, q → 200 Page[RenewalListItem]; 401/403/422. |
| API-REN-002 | POST | /api/v1/renewals | Create renewals (draft for documents). | ren.renewals:C | RenewalCreate → 201 RenewalRead; 409 DUPLICATE_*, 422. |
| API-REN-003 | GET | /api/v1/renewals/{id} | Get one renewals with lines and links. | ren.renewals:V | → 200 RenewalRead; 404. |
| API-REN-004 | PATCH | /api/v1/renewals/{id} | Update renewals (draft/editable fields only). | ren.renewals:U | RenewalUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-005 | POST | /api/v1/renewals/{id}/link | Link action on renewals. | ren.renewals:M | LinkRequest (row_version, parameters) → 200 RenewalRead; 409 INVALID_STATE, 422. |
| API-REN-006 | GET | /api/v1/eligibility | List eligibility (paged, filtered, sorted, scoped). | ren.eligibility:V | Query: page, page_size, sort, filter, q → 200 Page[EligibilityListItem]; 401/403/422. |
| API-REN-007 | POST | /api/v1/eligibility | Create eligibility (draft for documents). | ren.eligibility:C | EligibilityCreate → 201 EligibilityRead; 409 DUPLICATE_*, 422. |
| API-REN-008 | GET | /api/v1/eligibility/{id} | Get one eligibility with lines and links. | ren.eligibility:V | → 200 EligibilityRead; 404. |
| API-REN-009 | PATCH | /api/v1/eligibility/{id} | Update eligibility (draft/editable fields only). | ren.eligibility:U | EligibilityUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-010 | POST | /api/v1/eligibility/{id}/check | Check action on eligibility. | ren.eligibility:M | CheckRequest (row_version, parameters) → 200 EligibilityRead; 409 INVALID_STATE, 422. |
| API-REN-011 | GET | /api/v1/year-links | List year links (paged, filtered, sorted, scoped). | ren.year_links:V | Query: page, page_size, sort, filter, q → 200 Page[YearLinkListItem]; 401/403/422. |
| API-REN-012 | POST | /api/v1/year-links | Create year links (draft for documents). | ren.year_links:C | YearLinkCreate → 201 YearLinkRead; 409 DUPLICATE_*, 422. |
| API-REN-013 | GET | /api/v1/year-links/{id} | Get one year links with lines and links. | ren.year_links:V | → 200 YearLinkRead; 404. |
| API-REN-014 | PATCH | /api/v1/year-links/{id} | Update year links (draft/editable fields only). | ren.year_links:U | YearLinkUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-015 | POST | /api/v1/year-links/{id}/validate | Validate action on year links. | ren.year_links:M | ValidateRequest (row_version, parameters) → 200 YearLinkRead; 409 INVALID_STATE, 422. |
| API-REN-016 | GET | /api/v1/renewal-diffs | List renewal diffs (paged, filtered, sorted, scoped). | ren.renewal_diffs:V | Query: page, page_size, sort, filter, q → 200 Page[RenewalDiffListItem]; 401/403/422. |
| API-REN-017 | POST | /api/v1/renewal-diffs | Create renewal diffs (draft for documents). | ren.renewal_diffs:C | RenewalDiffCreate → 201 RenewalDiffRead; 409 DUPLICATE_*, 422. |
| API-REN-018 | GET | /api/v1/renewal-diffs/{id} | Get one renewal diffs with lines and links. | ren.renewal_diffs:V | → 200 RenewalDiffRead; 404. |
| API-REN-019 | PATCH | /api/v1/renewal-diffs/{id} | Update renewal diffs (draft/editable fields only). | ren.renewal_diffs:U | RenewalDiffUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-020 | POST | /api/v1/renewal-diffs/{id}/acknowledge | Acknowledge action on renewal diffs. | ren.renewal_diffs:M | AcknowledgeRequest (row_version, parameters) → 200 RenewalDiffRead; 409 INVALID_STATE, 422. |
| API-REN-021 | GET | /api/v1/successions | List successions (paged, filtered, sorted, scoped). | ren.successions:V | Query: page, page_size, sort, filter, q → 200 Page[SuccessionListItem]; 401/403/422. |
| API-REN-022 | POST | /api/v1/successions | Create successions (draft for documents). | ren.successions:C | SuccessionCreate → 201 SuccessionRead; 409 DUPLICATE_*, 422. |
| API-REN-023 | GET | /api/v1/successions/{id} | Get one successions with lines and links. | ren.successions:V | → 200 SuccessionRead; 404. |
| API-REN-024 | PATCH | /api/v1/successions/{id} | Update successions (draft/editable fields only). | ren.successions:U | SuccessionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-REN-025 | POST | /api/v1/successions/{id}/complete | Complete action on successions. | ren.successions:M | CompleteRequest (row_version, parameters) → 200 SuccessionRead; 409 INVALID_STATE, 422. |


### 15.10 M09 Document production Endpoints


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


### 15.11 M10 Monthly reporting Endpoints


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


### 15.12 M11 Access migration Endpoints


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


### 15.13 M12 Oversight and retention Endpoints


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


### 15.14 M13 Jurisdiction policies Endpoints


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


### 15.15 M14 Languages and formats Endpoints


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


### 15.16 M15 Privacy and data governance Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-GOV-001 | GET | /api/v1/data-policies | List data policies (paged, filtered, sorted, scoped). | gov.data_policies:V | Query: page, page_size, sort, filter, q → 200 Page[DataPolicieListItem]; 401/403/422. |
| API-GOV-002 | POST | /api/v1/data-policies | Create data policies (draft for documents). | gov.data_policies:C | DataPolicieCreate → 201 DataPolicieRead; 409 DUPLICATE_*, 422. |
| API-GOV-003 | GET | /api/v1/data-policies/{id} | Get one data policies with lines and links. | gov.data_policies:V | → 200 DataPolicieRead; 404. |
| API-GOV-004 | PATCH | /api/v1/data-policies/{id} | Update data policies (draft/editable fields only). | gov.data_policies:U | DataPolicieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-005 | POST | /api/v1/data-policies/{id}/publish | Publish action on data policies. | gov.data_policies:M | PublishRequest (row_version, parameters) → 200 DataPolicieRead; 409 INVALID_STATE, 422. |
| API-GOV-006 | GET | /api/v1/residency-rules | List residency rules (paged, filtered, sorted, scoped). | gov.residency_rules:V | Query: page, page_size, sort, filter, q → 200 Page[ResidencyRuleListItem]; 401/403/422. |
| API-GOV-007 | POST | /api/v1/residency-rules | Create residency rules (draft for documents). | gov.residency_rules:C | ResidencyRuleCreate → 201 ResidencyRuleRead; 409 DUPLICATE_*, 422. |
| API-GOV-008 | GET | /api/v1/residency-rules/{id} | Get one residency rules with lines and links. | gov.residency_rules:V | → 200 ResidencyRuleRead; 404. |
| API-GOV-009 | PATCH | /api/v1/residency-rules/{id} | Update residency rules (draft/editable fields only). | gov.residency_rules:U | ResidencyRuleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-010 | POST | /api/v1/residency-rules/{id}/enforce | Enforce action on residency rules. | gov.residency_rules:M | EnforceRequest (row_version, parameters) → 200 ResidencyRuleRead; 409 INVALID_STATE, 422. |
| API-GOV-011 | GET | /api/v1/privacy-cases | List privacy cases (paged, filtered, sorted, scoped). | gov.privacy_cases:V | Query: page, page_size, sort, filter, q → 200 Page[PrivacyCaseListItem]; 401/403/422. |
| API-GOV-012 | POST | /api/v1/privacy-cases | Create privacy cases (draft for documents). | gov.privacy_cases:C | PrivacyCaseCreate → 201 PrivacyCaseRead; 409 DUPLICATE_*, 422. |
| API-GOV-013 | GET | /api/v1/privacy-cases/{id} | Get one privacy cases with lines and links. | gov.privacy_cases:V | → 200 PrivacyCaseRead; 404. |
| API-GOV-014 | PATCH | /api/v1/privacy-cases/{id} | Update privacy cases (draft/editable fields only). | gov.privacy_cases:U | PrivacyCaseUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-015 | POST | /api/v1/privacy-cases/{id}/review | Review action on privacy cases. | gov.privacy_cases:M | ReviewRequest (row_version, parameters) → 200 PrivacyCaseRead; 409 INVALID_STATE, 422. |
| API-GOV-016 | GET | /api/v1/disclosures | List disclosures (paged, filtered, sorted, scoped). | gov.disclosures:V | Query: page, page_size, sort, filter, q → 200 Page[DisclosureListItem]; 401/403/422. |
| API-GOV-017 | POST | /api/v1/disclosures | Create disclosures (draft for documents). | gov.disclosures:C | DisclosureCreate → 201 DisclosureRead; 409 DUPLICATE_*, 422. |
| API-GOV-018 | GET | /api/v1/disclosures/{id} | Get one disclosures with lines and links. | gov.disclosures:V | → 200 DisclosureRead; 404. |
| API-GOV-019 | POST | /api/v1/disclosures/{id}/release-data | Release data action on disclosures. | gov.disclosures:A | ReleaseDataRequest (row_version, parameters) → 200 DisclosureRead; 409 INVALID_STATE, 422. |
| API-GOV-020 | GET | /api/v1/erasure-jobs | List erasure jobs (paged, filtered, sorted, scoped). | gov.erasure_jobs:V | Query: page, page_size, sort, filter, q → 200 Page[ErasureJobListItem]; 401/403/422. |
| API-GOV-021 | POST | /api/v1/erasure-jobs | Create erasure jobs (draft for documents). | gov.erasure_jobs:C | ErasureJobCreate → 201 ErasureJobRead; 409 DUPLICATE_*, 422. |
| API-GOV-022 | GET | /api/v1/erasure-jobs/{id} | Get one erasure jobs with lines and links. | gov.erasure_jobs:V | → 200 ErasureJobRead; 404. |
| API-GOV-023 | PATCH | /api/v1/erasure-jobs/{id} | Update erasure jobs (draft/editable fields only). | gov.erasure_jobs:U | ErasureJobUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. |
| API-GOV-024 | POST | /api/v1/erasure-jobs/{id}/execute | Execute action on erasure jobs. | gov.erasure_jobs:M | ExecuteRequest (row_version, parameters) → 200 ErasureJobRead; 409 INVALID_STATE, 422. |


### 15.17 M16 Enterprise operations Endpoints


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


### 15.18 Issue example

An approver opens an authorized decision with series last value 114. POST /api/v1/letters/{id}/issue with an idempotency key and the pending letter version. The first success returns letter number 115 and its snapshot reference. Replay returns the same reference. A conflicting decision returns 409 and leaves the series unchanged.


### 15.19 Enterprise failure contracts


| Request | Preconditions | Observable result |
|---|---|---|
| POST /api/v1/policy-versions/{id}/ratify | Different author and reviewer, current row version and evidence reference | 200 with revision and dates. Return 409 POLICY_OVERLAP on a collision. |
| POST /api/v1/letters/{id}/issue | Approved decision, resolved transition rule and valid lease | Return 409 POLICY_REVIEW_REQUIRED if evidence changed or 503 WRITER_UNAVAILABLE when ownership is uncertain. |
| POST /api/v1/service-sites/{id}/promote-site | Approved region, independent authorization and expected epoch | Reject an old epoch with 409 STALE_EPOCH. Reject a disallowed region with 403 REGION_DENIED. |
| POST /api/v1/disclosures/{id}/release-data | Named recipient and approved field manifest | Return a scoped grant and expiry. A consumed link returns 410 on redemption. |

Use office and authority claims from the verified session. Ignore unsigned locale and office hints when checking permission. For a retryable outage, return a request reference and retry delay. Submit the identical idempotency key after recovery. No error payload may echo identity evidence.

<a id="section-16"></a>


# 16. Role and Permission Matrix

V view, C create, U edit, M execute a controlled operation, A authorize. Resource and state restrictions override module grants.


### 16.1 Roles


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


### 16.2 Role-by-Module Permission Matrix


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

**Permission catalogue.** The backend defines 311 permission codes (one per resource and action letter used by an endpoint). Examples: `lic.letters:M`, `rev.decisions:A`. The full list is generated from the API inventory (Appendix D) and seeded by migration.


### 16.3 Resource restrictions

Module grants are ceilings. Only an approver can finalize a decision. Reviewers prepare recommendations and draft decision data. Only service identities can write audit events, session records, sealed snapshots or series counters. Administrative scope does not imply case access.


### 16.4 District restrictions

Use the premises district for licensing access. Staff with multiple districts must select one before export. Omit identity fields from analyst responses.


### 16.5 Separation

The approver must differ from both submitter and reviewer. An auditor signing a disposal cannot be its requester. Provision a new authority only through an installation administrator.


### 16.6 Resource and action restrictions

Module permissions are an upper bound. Apply these rules before evaluating record scope. Unlisted elevated actions are denied.


| Role | Allowed activity | Explicit limit |
|---|---|---|
| Policy manager | Prepare profiles, classes and territorial settings. | Cannot ratify a version. |
| Approver | Ratify a policy or decide a licence after reviewing evidence. | Cannot sign an item they authored, submitted or reviewed. |
| Intake clerk | Bind an eligible case to a policy and record verified name forms. | JUR and LOC create and execute rights apply only to case_policies and name_forms. |
| Localization lead and registrar | Prepare translations and independently sign print proofs respectively. | A proof author cannot sign the same revision. |
| Privacy officer | Review a verified request and prepare the approved subset. | A second assigned officer must authorize disclosure or erasure. |
| Operations lead | Administer provider mappings and recovery runs. | Promotion requires a distinct verifier. No ordinary authority to read case files. |
| Auditor | Inspect scoped event and governance metadata. | Never return identity values, raw disclosures or provider secrets in oversight screens. |

<a id="section-17"></a>


# 17. Data Validation Rules


| Rule | Reject condition | Response |
|---|---|---|
| VR-01 | Birth date after local today | 422 on dob |
| VR-02 | Prior letter cycle or owner mismatch | Stop automatic renewal and request review |
| VR-03 | Unsupported date text in import | Hold raw source value for comparison |
| VR-04 | Missing official language field | Block final preview and identify field |

<a id="section-18"></a>


# 18. Error Handling

Return a stable code, localized explanation, field path and correlation ID. On 409 preserve edits and show the latest revision. On a print outage display queued status and permit retry of the same job. Never allocate another letter number to recover printing.

<a id="section-19"></a>


# 19. Security Requirements

Protect national identifiers, dates of birth, phone numbers and residence histories at every output boundary. Use synthetic test fixtures. Review all access to migration exceptions before cutover.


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

<a id="section-20"></a>


# 20. Reporting Requirements

Reconcile two views separately. Legacy comparison follows the saved status filter and inner joins. Operational monthly reporting selects issued letters by local issue date from month start inclusive to next month start exclusive. Group by sealed district and request type. List voids separately with effective dates. Exclude unverified imports from operational totals. An authorized named register may include contact details only with documented purpose.


### 20.1 Report Catalogue


| Report ID | Report Title | Domain | Mandatory Parameters | Output Columns and Aggregations |
|---|---|---|---|---|
| RPT-01 | Staff access register | Staff access | Authority, date range | Reference, office_code, office_name |
| RPT-02 | Administrative geography register | Administrative geography | Authority, date range | Reference, tenants, branch_code, name_kh, name_en |
| RPT-03 | Applicant register register | Applicant register | Authority, date range | Reference, tenants, family_kh, given_kh, family_en, given_en, dob, gender, nationality, phone |
| RPT-04 | Business premises register | Business premises | Authority, date range | Reference, customers, trading_name |
| RPT-05 | Application intake register | Application intake | Authority, date range | Reference, tenants, year_value, opens_on, closes_on |
| RPT-06 | Case review register | Case review | Authority, date range | Reference, submissions, users, due_on |
| RPT-07 | Licence letters register | Licence letters | Authority, date range | Reference, operation_years, prefix, last_value |
| RPT-08 | Annual renewal register | Annual renewal | Authority, date range | Reference, applications, letters, old_letter_no |
| RPT-09 | Document production register | Document production | Authority, date range | Reference, tenants, form_kind, locale, revision_no |
| RPT-10 | Period reconciliation | Monthly reporting | Authority, date range | Reference, tenants, starts_on, ends_on |
| RPT-11 | District issue totals | Monthly reporting | Authority, date range | Reference, periods, districts, new_count, renewal_count |
| RPT-12 | Monthly letter register | Monthly reporting | Authority, date range | Reference, periods, letters, ordinal |
| RPT-13 | Frozen report history | Monthly reporting | Authority, date range | Reference, periods, filter_json, as_of |
| RPT-14 | Access migration register | Access migration | Authority, date range | Reference, tenants, file_digest, captured_at |
| RPT-15 | Oversight and retention register | Oversight and retention | Authority, date range | Reference, tenants, actor_ref, event_type, object_ref, occurred_at |
| RPT-16 | Policy coverage | Jurisdiction policies | Office, class, instant | Office, version, start, end, approver, gap |
| RPT-17 | Certificate language readiness | Languages and formats | Class, form type, revision | Language, font digest, proof, reviewer |
| RPT-18 | Privacy request queue | Privacy and data governance | Request type, local due interval | Case ID, deadline, state, decision, grant expiry |
| RPT-19 | Regional recovery evidence | Enterprise operations | Authority, drill date, site | Region, checkpoint, fencing epoch, elapsed minutes, evidence |


### 20.2 Report Logic, Sources, Permissions and Currency Treatment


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

<a id="section-21"></a>


# 21. Integration Requirements


| ID | Boundary | Recovery |
|---|---|---|
| INT-01 | Read-only Access extraction with field allowlist | Restart by batch digest |
| INT-02 | Private object store for attachments and templates | Compare checksum before release |
| INT-03 | Profile-sized PDF download through authenticated print queue | Retry job with same letter reference |
| INT-04 | Enterprise sign-in with OpenID Connect and authority-specific identity binding | If provider verification fails deny new sessions. Preserve only an incident reference. |
| INT-05 | Staff lifecycle events via an approved SCIM adapter or equivalent directory feed | Record event position and replay from the last accepted sequence. |
| INT-06 | Regional recovery and alert delivery | Retry using the incident ID. Do not send applicant details. |

<a id="section-22"></a>


# 22. Acceptance Criteria

Release requires every mandatory acceptance test to pass, zero unexplained source keys, an isolated restore, evidence of cross-district denial and approval of all printed variants. Attach evidence to the release record. No test execution is claimed in this specification.

**Deployment evidence required per authority**


| Gate | Pass condition | Evidence owner |
|---|---|---|
| Legal profile | Exactly one approved version per active class with signed local review. | Licensing director |
| Territory and language | Test cases reach the correct reporting region. Every official variant has a signed, readable proof. | Registrar |
| Data location | All primary, backup and recovery locations appear on the approved manifest. | Privacy officer |
| Isolation | No records, files, cached results or exports cross the two test authorities. | Security reviewer |
| Recovery | Restore inside the approved region, reconcile every series and verify deletion replay. | Operations lead |
| Cutover | Every Access row is loaded or has an approved exception. Validate held cases separately. | Migration lead |

A failed gate blocks that authority. The acceptance record must identify the build, policy revision, tested data fixture, expected and observed outcomes, reviewer and date. Repeat affected checks when a policy, template or deployment region changes.


### 22.1 Functional Acceptance Criteria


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
| AC-021 | Check customers | FR-021; BR-CUS-01 | Tomorrow fails with a field error. |
| AC-022 | Inspect customers | FR-022 | Given two customers records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-023 | Match identities | FR-023; BR-CUS-02 | Two identical keys yield one masked candidate. |
| AC-024 | Inspect identities | FR-024 | Given two identities records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-025 | Confirm addresses | FR-025; BR-CUS-03 | Changing current village leaves all four birth levels intact. |
| AC-026 | Inspect addresses | FR-026 | Given two addresses records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-027 | Index aliases | FR-027 | Searching SOK returns the linked person once. |
| AC-028 | Inspect aliases | FR-028 | Given two aliases records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-029 | Resolve duplicate cases | FR-029 | Two applicants sharing a phone remain distinct until review. |
| AC-030 | Inspect duplicate cases | FR-030 | Given two duplicate cases records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-031 | Verify companies | FR-031; BR-SIT-01 | Two spaces inside a submitted trading name survive preview. |
| AC-032 | Inspect companies | FR-032 | Given two companies records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-033 | Check stores | FR-033; BR-SIT-02 | 007 and ០០៧ appear in their respective layouts. |
| AC-034 | Inspect stores | FR-034 | Given two stores records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-035 | Confirm site addresses | FR-035; BR-SIT-03 | A missing Khmer line produces one correction. |
| AC-036 | Inspect site addresses | FR-036 | Given two site addresses records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-037 | Apply site changes | FR-037 | A move to D2 leaves the home in D1. |
| AC-038 | Inspect site changes | FR-038 | Given two site changes records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-039 | Complete site checks | FR-039 | A move after inspection invalidates the old result. |
| AC-040 | Inspect site checks | FR-040 | Given two site checks records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-041 | Open operation years | FR-041; BR-APP-01 | A second open 2027 window fails. |
| AC-042 | Inspect operation years | FR-042 | Given two operation years records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-043 | Submit applications | FR-043; BR-APP-02 | Store S2 owned by another person returns 422. |
| AC-044 | Inspect applications | FR-044 | Given two applications records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-045 | Publish requirements | FR-045; BR-APP-03 | A prior letter is required only on the renewal list. |
| AC-046 | Inspect requirements | FR-046 | Given two requirements records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-047 | Accept evidence | FR-047 | A rejected file leaves the position outstanding. |
| AC-048 | Inspect evidence | FR-048 | Given two evidence records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-049 | Freeze submissions | FR-049 | Correcting revision 1 creates revision 2. |
| AC-050 | Inspect submissions | FR-050 | Given two submissions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-051 | Claim assignments | FR-051; BR-REV-01 | Two simultaneous claims produce one winner. |
| AC-052 | Inspect assignments | FR-052 | Given two assignments records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-053 | Raise findings | FR-053; BR-REV-02 | One unresolved stall mismatch blocks clearance. |
| AC-054 | Inspect findings | FR-054 | Given two findings records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-055 | Close corrections | FR-055; BR-REV-03 | A blank response leaves the finding open. |
| AC-056 | Inspect corrections | FR-056 | Given two corrections records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-057 | Forward recommendations | FR-057 | A revision 1 recommendation cannot clear revision 2. |
| AC-058 | Inspect recommendations | FR-058 | Given two recommendations records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-059 | Authorize decisions | FR-059 | The submitting officer receives 403 on self-approval. |
| AC-060 | Inspect decisions | FR-060 | Given two decisions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-061 | Reserve number series | FR-061; BR-LIC-01 | With the counter at 114, two concurrent reservations yield 115 and 116. |
| AC-062 | Inspect number series | FR-062 | Given two number series records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-063 | Issue letters | FR-063; BR-LIC-02 | Two identical requests create one letter. |
| AC-064 | Inspect letters | FR-064 | Given two letters records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-065 | Seal letter snapshots | FR-065; BR-LIC-03 | A later surname change leaves the sealed digest unchanged. |
| AC-066 | Inspect letter snapshots | FR-066 | Given two letter snapshots records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-067 | Confirm voids | FR-067 | Voiding 115 leaves 116 as the next slot if 115 was last. |
| AC-068 | Inspect voids | FR-068 | Given two voids records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-069 | Link replacements | FR-069 | A replacement points back to one superseded original. |
| AC-070 | Inspect replacements | FR-070 | Given two replacements records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-071 | Link renewals | FR-071; BR-REN-01 | Two matching historical numbers force manual selection. |
| AC-072 | Inspect renewals | FR-072 | Given two renewals records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-073 | Check eligibility | FR-073; BR-REN-02 | A different owner sends the case to review. |
| AC-074 | Inspect eligibility | FR-074 | Given two eligibility records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-075 | Validate year links | FR-075; BR-REN-03 | A 2026 to 2026 renewal fails. |
| AC-076 | Inspect year links | FR-076 | Given two year links records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-077 | Acknowledge renewal diffs | FR-077 | Two changed descriptions show two differences. |
| AC-078 | Inspect renewal diffs | FR-078 | Given two renewal diffs records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
| AC-079 | Complete successions | FR-079 | A rejected 2027 request leaves 2026 history unchanged. |
| AC-080 | Inspect successions | FR-080 | Given two successions records, an exact ID returns only the selected record. A foreign authority ID returns 404 without field values. |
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
| AC-141 | Data policies | FR-141; BR-GOV-01 | The unapproved field is absent from intake, API output and analytics. |
| AC-142 | Data policies · Scope | FR-142; BR-GOV-01 | A mandatory unapproved identifier blocks activation of the affected profile. |
| AC-143 | Residency rules | FR-143; BR-GOV-02 | The transfer stops before any object is written and an alert identifies the policy. |
| AC-144 | Residency rules · Continuity | FR-144; BR-GOV-02 | With only R2 reachable, the affected service remains unavailable and records the reason. |
| AC-145 | Privacy cases | FR-145 | The deadline is Wednesday 10 March in the authority zone. |
| AC-146 | Privacy cases · Policy check | FR-146 | One amendment links to the original and the original digest remains unchanged. |
| AC-147 | Disclosures | FR-147 | No witness identity or contact field leaves the authority. |
| AC-148 | Disclosures · Validation | FR-148 | A second retrieval returns 410 and adds a denied event. |
| AC-149 | Erasure jobs | FR-149 | One item is removed and one is deferred with a hold reference. |
| AC-150 | Erasure jobs · Audit | FR-150 | A restored deleted identifier is absent from the first user search. |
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


### 22.2 Non-Functional and Security Acceptance Criteria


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

<a id="section-23"></a>


# 23. Test Scenarios (Given-When-Then)

Use synthetic authorities A and B and districts D1 and D2. Reset series before each scenario. Capture HTTP response, database delta and audit correlation for comparison.

In addition to the scenarios below, every acceptance criterion in Section 22 is executed as an acceptance test case with ID AT-NNN equal to its AC number (e.g. AT-045 verifies AC-045 and FR-045); the traceability matrix lists both.


### 23.1 Staff access

**TS-001 — Tenants control** (Negative; traces: FR-001; no rule)

GIVEN An existing authority uses code BMC,

WHEN Invoke register for tenants and inspect the stored result,

THEN A second BMC fails with 409.

**TS-002 — Users control** (Positive; traces: FR-003; no rule)

GIVEN Five disabled staff profiles have no verified factor,

WHEN Invoke activate for users and inspect the stored result,

THEN Five imported profiles produce zero enabled logins.

**TS-003 — Roles control** (Negative; traces: FR-005; no rule)

GIVEN An intake clerk already holds a grant for D1,

WHEN Invoke assign for roles and inspect the stored result,

THEN Adding approver to an intake clerk fails.

**TS-004 — Grants control** (Negative; traces: FR-007; no rule)

GIVEN A D1 grant ended at the last local midnight,

WHEN Invoke expire for grants and inspect the stored result,

THEN At midnight a grant ending yesterday returns 403.

**TS-005 — Sessions control** (Negative; traces: FR-009; no rule)

GIVEN One suspended profile has two live refresh tokens,

WHEN Invoke revoke for sessions and inspect the stored result,

THEN Two open sessions both fail their next refresh.


### 23.2 Administrative geography

**TS-006 — Provinces control** (Positive; traces: FR-011; no rule)

GIVEN The source province code is the text 02,

WHEN Invoke publish for provinces and inspect the stored result,

THEN Code 02 survives export and import unchanged.

**TS-007 — Districts control** (Positive; traces: FR-013; no rule)

GIVEN District D1 belongs only to P1 and is currently selected,

WHEN Invoke validate for districts and inspect the stored result,

THEN Choosing P2 removes D1 of P1.

**TS-008 — Communes control** (Negative; traces: FR-015; no rule)

GIVEN Commune C1 belongs to D1 but the draft specifies D2,

WHEN Invoke verify for communes and inspect the stored result,

THEN C1 under D1 cannot be saved under D2.

**TS-009 — Villages control** (Positive; traces: FR-017; no rule)

GIVEN Two communes each contain a village with the same spelling,

WHEN Invoke resolve for villages and inspect the stored result,

THEN Two same-name villages show two parent paths.

**TS-010 — Geo Changes control** (Positive; traces: FR-019; no rule)

GIVEN A sealed 2026 letter predates a 2027 village rename,

WHEN Invoke apply for geo changes and inspect the stored result,

THEN A 2026 reprint retains the original village after a 2027 rename.


### 23.3 Applicant register

**TS-011 — Customers control** (Negative; traces: FR-021; no rule)

GIVEN The birth date entered is tomorrow in Phnom Penh,

WHEN Invoke check for customers and inspect the stored result,

THEN Tomorrow fails with a field error.

**TS-012 — Identities control** (Positive; traces: FR-023; no rule)

GIVEN A stored normalized identity matches a new entry,

WHEN Invoke match for identities and inspect the stored result,

THEN Two identical keys yield one masked candidate.

**TS-013 — Addresses control** (Positive; traces: FR-025; no rule)

GIVEN Birth and current paths initially point to the same village,

WHEN Invoke confirm for addresses and inspect the stored result,

THEN Changing current village leaves all four birth levels intact.

**TS-014 — Aliases control** (Positive; traces: FR-027; no rule)

GIVEN One person has SOK as both family name and alias,

WHEN Invoke index for aliases and inspect the stored result,

THEN Searching SOK returns the linked person once.

**TS-015 — Duplicate Cases control** (Positive; traces: FR-029; no rule)

GIVEN Two separate identity records share one household phone,

WHEN Invoke resolve for duplicate cases and inspect the stored result,

THEN Two applicants sharing a phone remain distinct until review.


### 23.4 Business premises

**TS-016 — Companies control** (Positive; traces: FR-031; no rule)

GIVEN The trading name contains two internal spaces,

WHEN Invoke verify for companies and inspect the stored result,

THEN Two spaces inside a submitted trading name survive preview.

**TS-017 — Stores control** (Positive; traces: FR-033; no rule)

GIVEN Stall identifiers are 007 and ០០៧,

WHEN Invoke check for stores and inspect the stored result,

THEN 007 and ០០៧ appear in their respective layouts.

**TS-018 — Site Addresses control** (Positive; traces: FR-035; no rule)

GIVEN The English address is complete and the Khmer line empty,

WHEN Invoke confirm for site addresses and inspect the stored result,

THEN A missing Khmer line produces one correction.

**TS-019 — Site Changes control** (Positive; traces: FR-037; no rule)

GIVEN An owner lives in D1 and the store moves to D2,

WHEN Invoke apply for site changes and inspect the stored result,

THEN A move to D2 leaves the home in D1.

**TS-020 — Site Checks control** (Positive; traces: FR-039; no rule)

GIVEN An inspection refers to the location before a move,

WHEN Invoke complete for site checks and inspect the stored result,

THEN A move after inspection invalidates the old result.


### 23.5 Application intake

**TS-021 — Operation Years control** (Negative; traces: FR-041; no rule)

GIVEN An open 2027 window already spans the proposed dates,

WHEN Invoke open for operation years and inspect the stored result,

THEN A second open 2027 window fails.

**TS-022 — Applications control** (Negative; traces: FR-043; no rule)

GIVEN Applicant A selects store S2 belonging to B,

WHEN Invoke submit for applications and inspect the stored result,

THEN Store S2 owned by another person returns 422.

**TS-023 — Requirements control** (Positive; traces: FR-045; no rule)

GIVEN A new request and a renewal use the same year,

WHEN Invoke publish for requirements and inspect the stored result,

THEN A prior letter is required only on the renewal list.

**TS-024 — Evidence control** (Positive; traces: FR-047; no rule)

GIVEN The scanner rejected the only attachment for a checklist item,

WHEN Invoke accept for evidence and inspect the stored result,

THEN A rejected file leaves the position outstanding.

**TS-025 — Submissions control** (Positive; traces: FR-049; no rule)

GIVEN Revision 1 was submitted before a spelling correction,

WHEN Invoke freeze for submissions and inspect the stored result,

THEN Correcting revision 1 creates revision 2.


### 23.6 Case review

**TS-026 — Assignments control** (Concurrency; traces: FR-051; no rule)

GIVEN Two reviewers claim the same unassigned revision simultaneously,

WHEN Invoke claim for assignments and inspect the stored result,

THEN Two simultaneous claims produce one winner.

**TS-027 — Findings control** (Negative; traces: FR-053; no rule)

GIVEN A stall number mismatch is marked mandatory,

WHEN Invoke raise for findings and inspect the stored result,

THEN One unresolved stall mismatch blocks clearance.

**TS-028 — Corrections control** (Positive; traces: FR-055; no rule)

GIVEN A clerk supplies a blank response to an open defect,

WHEN Invoke close for corrections and inspect the stored result,

THEN A blank response leaves the finding open.

**TS-029 — Recommendations control** (Negative; traces: FR-057; no rule)

GIVEN Revision 2 replaces a recommended first revision,

WHEN Invoke forward for recommendations and inspect the stored result,

THEN A revision 1 recommendation cannot clear revision 2.

**TS-030 — Decisions control** (Negative; traces: FR-059; no rule)

GIVEN The authenticated officer also submitted this case,

WHEN Invoke authorize for decisions and inspect the stored result,

THEN The submitting officer receives 403 on self-approval.


### 23.7 Licence letters

**TS-031 — Number Series control** (Concurrency; traces: FR-061; no rule)

GIVEN The locked series ends at 114 and two distinct approvals are ready,

WHEN Invoke reserve for number series and inspect the stored result,

THEN With the counter at 114, two concurrent reservations yield 115 and 116.

**TS-032 — Letters control** (Positive; traces: FR-063; no rule)

GIVEN Two requests share an approved decision and idempotency key,

WHEN Invoke issue for letters and inspect the stored result,

THEN Two identical requests create one letter.

**TS-033 — Letter Snapshots control** (Positive; traces: FR-065; no rule)

GIVEN An issued snapshot precedes a surname correction,

WHEN Invoke seal for letter snapshots and inspect the stored result,

THEN A later surname change leaves the sealed digest unchanged.

**TS-034 — Voids control** (Positive; traces: FR-067; no rule)

GIVEN The highest allocated letter is 115 with no later allocations,

WHEN Invoke confirm for voids and inspect the stored result,

THEN Voiding 115 leaves 116 as the next slot if 115 was last.

**TS-035 — Replacements control** (Positive; traces: FR-069; no rule)

GIVEN An authorized correction references a single issued original,

WHEN Invoke link for replacements and inspect the stored result,

THEN A replacement points back to one superseded original.


### 23.8 Annual renewal

**TS-036 — Renewals control** (Positive; traces: FR-071; no rule)

GIVEN Two imported letters share the requested prior number,

WHEN Invoke link for renewals and inspect the stored result,

THEN Two matching historical numbers force manual selection.

**TS-037 — Eligibility control** (Positive; traces: FR-073; no rule)

GIVEN The proposed holder differs from the previous holder,

WHEN Invoke check for eligibility and inspect the stored result,

THEN A different owner sends the case to review.

**TS-038 — Year Links control** (Negative; traces: FR-075; no rule)

GIVEN Both target and previous year are 2026,

WHEN Invoke validate for year links and inspect the stored result,

THEN A 2026 to 2026 renewal fails.

**TS-039 — Renewal Diffs control** (Positive; traces: FR-077; no rule)

GIVEN The draft changes both language descriptions only,

WHEN Invoke acknowledge for renewal diffs and inspect the stored result,

THEN Two changed descriptions show two differences.

**TS-040 — Successions control** (Positive; traces: FR-079; no rule)

GIVEN The 2027 successor was refused after a valid 2026 issue,

WHEN Invoke complete for successions and inspect the stored result,

THEN A rejected 2027 request leaves 2026 history unchanged.


### 23.9 Document production

**TS-041 — Templates control** (Positive; traces: FR-081; no rule)

GIVEN A renewal has a verified predecessor and two layouts are available,

WHEN Invoke publish for templates and inspect the stored result,

THEN A renewal selects the old-licence request layout.

**TS-042 — Certificates control** (Positive; traces: FR-083; no rule)

GIVEN A pending letter has no sealed payload,

WHEN Invoke render for certificates and inspect the stored result,

THEN An unsealed letter produces no PDF.

**TS-043 — Receipts control** (Positive; traces: FR-085; no rule)

GIVEN The document type is acknowledgement with no collection,

WHEN Invoke record for receipts and inspect the stored result,

THEN An acknowledgement has no monetary amount.

**TS-044 — Print Jobs control** (Positive; traces: FR-087; no rule)

GIVEN An approved job requests two copies of one certificate,

WHEN Invoke release for print jobs and inspect the stored result,

THEN A two-copy job records two copies against one job.

**TS-045 — Reprints control** (Positive; traces: FR-089; no rule)

GIVEN One copy has already been released and a reason supplied,

WHEN Invoke approve for reprints and inspect the stored result,

THEN A second print displays COPY with the original reference.


### 23.10 Monthly reporting

**TS-046 — Periods control** (Positive; traces: FR-091; no rule)

GIVEN A letter falls at January 1 midnight after the selected December,

WHEN Invoke close for periods and inspect the stored result,

THEN January 1 at midnight is outside December.

**TS-047 — District Totals control** (Positive; traces: FR-093; no rule)

GIVEN D1 has seven new letters and three renewals in the selected period,

WHEN Invoke calculate for district totals and inspect the stored result,

THEN Seven new and three renewals give ten in D1.

**TS-048 — Monthly Rows control** (Positive; traces: FR-095; no rule)

GIVEN Only legacy IDs 12 and 19 pass the comparison filter,

WHEN Invoke rank for monthly rows and inspect the stored result,

THEN IDs 19 and 12 receive ranks 1 and 2.

**TS-049 — Report Runs control** (Positive; traces: FR-097; no rule)

GIVEN A frozen run predates one additional issue,

WHEN Invoke freeze for report runs and inspect the stored result,

THEN Reopening the frozen run after one new issue shows the original count.

**TS-050 — Exports control** (Negative; traces: FR-099; no rule)

GIVEN A signed download grant was created exactly 15 minutes ago,

WHEN Invoke expire for exports and inspect the stored result,

THEN A 15 minute grant fails at minute 15.


### 23.11 Access migration

**TS-051 — Batches control** (Positive; traces: FR-101; no rule)

GIVEN The same Access file was already staged once,

WHEN Invoke stage for batches and inspect the stored result,

THEN A second upload of the same bytes creates no second batch.

**TS-052 — Source Rows control** (Positive; traces: FR-103; no rule)

GIVEN The source contains 114 status-zero records,

WHEN Invoke classify for source rows and inspect the stored result,

THEN 114 zero-status rows produce zero inferred approvals.

**TS-053 — Crosswalks control** (Positive; traces: FR-105; no rule)

GIVEN Two source tables both contain key 4,

WHEN Invoke bind for crosswalks and inspect the stored result,

THEN Customer cid 4 and commune cid 4 remain distinct.

**TS-054 — Exceptions control** (Positive; traces: FR-107; no rule)

GIVEN One source letter references an unknown customer,

WHEN Invoke resolve for exceptions and inspect the stored result,

THEN An unknown cid creates one exception and no issued letter.

**TS-055 — Reconciliations control** (Positive; traces: FR-109; no rule)

GIVEN The source has 114 letters with 112 loaded and two held,

WHEN Invoke signoff for reconciliations and inspect the stored result,

THEN 112 loaded plus 2 held reconcile to 114.


### 23.12 Oversight and retention

**TS-056 — Events control** (Positive; traces: FR-111; no rule)

GIVEN One authorized issue committed after a network retry,

WHEN Invoke verify for events and inspect the stored result,

THEN One successful issue yields one issue event.

**TS-057 — Access Reviews control** (Positive; traces: FR-113; no rule)

GIVEN A transferred user retains two grants from the previous district,

WHEN Invoke complete for access reviews and inspect the stored result,

THEN Two old district grants appear as two exceptions.

**TS-058 — Holds control** (Positive; traces: FR-115; no rule)

GIVEN A scheduled purge includes one held certificate,

WHEN Invoke place for holds and inspect the stored result,

THEN One held certificate survives a scheduled purge.

**TS-059 — Retention Rules control** (Positive; traces: FR-117; no rule)

GIVEN An unapproved schedule has no configured duration,

WHEN Invoke publish for retention rules and inspect the stored result,

THEN A missing duration schedules zero deletions.

**TS-060 — Disposals control** (Positive; traces: FR-119; no rule)

GIVEN A records hold was added after the disposal job was queued,

WHEN Invoke confirm for disposals and inspect the stored result,

THEN A hold arriving after scheduling cancels the removal.


### 23.13 Jurisdiction policies

**TS-061 — Jurisdictions verification** (Positive; traces: FR-121, FR-122; no rule)

GIVEN Two offices share country KH but use distinct authority IDs,

WHEN Activate both and search from the first office,

THEN Only the first authority appears in search and numbering.

**TS-062 — Policy versions verification** (Positive; traces: FR-123, FR-124; no rule)

GIVEN Version 1 ends at 00:00 on 1 January and version 2 begins then,

WHEN Publish version 2 and resolve the policy at the boundary,

THEN Exactly version 2 applies at midnight.

**TS-063 — Licence classes verification** (Calculation; traces: FR-125, FR-126; no rule)

GIVEN Class A permits renewal from 30 calendar days before 31 December 2027,

WHEN Try renewal on 30 November and 1 December local time,

THEN The first attempt is early and the second is eligible.

**TS-064 — Territories verification** (Positive; traces: FR-127, FR-128; no rule)

GIVEN The pilot uses two levels and Cambodia uses four,

WHEN Enter one complete premises address in each profile,

THEN Both save without invented intermediate places.

**TS-065 — Case policies verification** (Negative; traces: FR-129, FR-130; no rule)

GIVEN An application was submitted before a rule change affecting mandatory evidence,

WHEN Request issuance after the new policy takes effect,

THEN Issuance stops before allocation and the new requirement appears in review.


### 23.14 Languages and formats

**TS-066 — Locale packs verification** (Positive; traces: FR-131, FR-132; no rule)

GIVEN A synthetic ar locale has right-to-left layout and en fallback,

WHEN Open a saved draft and switch to ar with one untranslated help label,

THEN The help label uses English and the same draft ID and entered names remain.

**TS-067 — Name forms verification** (Positive; traces: FR-133, FR-134; no rule)

GIVEN An applicant presents a single legal name in the pilot language,

WHEN Verify the name and preview a new application,

THEN One name appears without blank punctuation or a generated family name.

**TS-068 — Format profiles verification** (Positive; traces: FR-135, FR-136; no rule)

GIVEN The issue date is 31 December 2027 in the authority calendar,

WHEN Open the certificate from two browser time zones,

THEN Both certificates preserve the same legal day and stored ISO date.

**TS-069 — Currency rules verification** (Calculation; traces: FR-137, FR-138; no rule)

GIVEN A test rule enables USD with two digits and half-up rounding,

WHEN Record the synthetic decimal amount 10.1250 in the test ledger adapter,

THEN The stored receipt amount is 10.13 USD and preserves the input and rule ID.

**TS-070 — Template reviews verification** (Negative; traces: FR-139, FR-140; no rule)

GIVEN The Khmer renewal proof is missing but both English proofs are signed,

WHEN Attempt to release the bilingual renewal template,

THEN Release is blocked and identifies the missing Khmer renewal proof.


### 23.15 Privacy and data governance

**TS-071 — Data policies verification** (Negative; traces: FR-141, FR-142; no rule)

GIVEN A proposed form contains ethnicity without an approved purpose,

WHEN Publish the field list and inspect the intake schema,

THEN The unapproved field is absent from intake, API output and analytics.

**TS-072 — Residency rules verification** (Negative; traces: FR-143, FR-144; no rule)

GIVEN Region R1 is permitted for case files and R2 is excluded,

WHEN Route one case backup to R2 during a recovery test,

THEN The transfer stops before any object is written and an alert identifies the policy.

**TS-073 — Privacy cases verification** (Calculation; traces: FR-145, FR-146; no rule)

GIVEN A policy sets a synthetic three-business-day target with no holidays after Friday 5 March 2027,

WHEN Open a verified request that Friday and count from the next business day,

THEN The deadline is Wednesday 10 March in the authority zone.

**TS-074 — Disclosures verification** (Positive; traces: FR-147, FR-148; no rule)

GIVEN An authorized extract contains an applicant and an unrelated witness,

WHEN Build the applicant copy and inspect the field manifest,

THEN No witness identity or contact field leaves the authority.

**TS-075 — Erasure jobs verification** (Positive; traces: FR-149, FR-150; no rule)

GIVEN Two eligible items exist and one receives a hold after scheduling,

WHEN Execute the approved job and compare the deletion manifest,

THEN One item is removed and one is deferred with a hold reference.


### 23.16 Enterprise operations

**TS-076 — Identity providers verification** (Negative; traces: FR-151, FR-152; no rule)

GIVEN Two providers present the same email with different subject identifiers,

WHEN Sign in through the second provider with no approved membership,

THEN The second identity receives no role and no linked session.

**TS-077 — Provisioning events verification** (Positive; traces: FR-153, FR-154; no rule)

GIVEN One user has two sessions and a queued personal export,

WHEN Apply a suspension event and poll both sessions and the export grant,

THEN Within 60 seconds neither session nor the grant permits access.

**TS-078 — Service sites verification** (Concurrency; traces: FR-155, FR-156; no rule)

GIVEN Two replicas receive a promotion request for the same authority,

WHEN Try to promote both during a simulated partition,

THEN At most one writer accepts an issue transaction.

**TS-079 — Recovery runs verification** (Negative; traces: FR-157, FR-158; no rule)

GIVEN A restored series ends at 114 but a signed receipt proves letter 115 was issued,

WHEN Run the reconciliation gate before enabling writes,

THEN The authority stays read-only until the missing issuance is reconciled.

**TS-080 — Incident records verification** (Positive; traces: FR-159, FR-160; no rule)

GIVEN A simulated cross-authority disclosure triggers the highest severity,

WHEN Open the incident and inspect the responder timeline,

THEN The assigned team receives an alert within five minutes without applicant data.


| Scenario type | Count |
|---|---|
| Negative | 19 |
| Positive | 55 |
| Concurrency | 3 |
| Calculation | 3 |
| Total | 80 |

<a id="section-24"></a>


# 24. Project Scope and Implementation Phases

1. Profile Access, secure accounts and reconcile geography.

2. Pilot customer search, store registration and submission.

3. Validate independent review, concurrent numbering and renewal linkage.

4. Compare print samples and monthly totals before approving cutover.

5. Freeze Access edits, import the final delta and monitor the first monthly close.


### 24.1 Global rollout sequence

Pilot the Cambodia baseline first. Run the synthetic second profile in a separate tenant with no real applicant data. Compare monthly counts and reprint the same sealed example before and after a policy revision. Open a second production jurisdiction only after its local reviewers approve the rules, handling of personal information, supported languages and hosting locations. Roll back by suspending new cases for that office while retaining all previously committed decisions.

<a id="section-25"></a>


# 25. Risks and Mitigation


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

<a id="section-26"></a>


# 26. Appendices

The appendices provide deployment, traceability, inventory and reference material. Appendices B, C, D, E and H are generated from the same requirement registry as Sections 7–23, so identifiers are consistent.

<a id="section-appendix-a"></a>


## Appendix A. Docker Compose Deployment Blueprint

Proposed Compose services and private dependencies follow. Pin approved image digests at release time. Expose only the TLS proxy to office clients.


| Service | Dependencies | Readiness gate |
|---|---|---|
| proxy | web, api | Certificate loaded |
| web | api | Login page responds |
| api | postgres, redis, minio | Schema version and policy tests pass |
| worker | redis, minio, postgres | Test render and storage check |
| backup | postgres, minio | Verify last restore manifest |

<a id="section-appendix-b"></a>


## Appendix B. Requirements Traceability Matrix

Each mandatory requirement has a numbered acceptance criterion and acceptance test. The matrix identifies related rules and scenario tests where applicable. A dash indicates no additional reference.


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
| FR-021 | Check customers | 2 | BR-CUS-01 | customers | API-CUS-005 | UI-CUS-01 | AC-021 | AT-021 ; TS-011 |
| FR-022 | Inspect customers | 2 | — | customers | API-CUS-001, API-CUS-003 | UI-CUS-01 | AC-022 | AT-022 |
| FR-023 | Match identities | 2 | BR-CUS-02 | identities | API-CUS-010 | UI-CUS-02 | AC-023 | AT-023 ; TS-012 |
| FR-024 | Inspect identities | 2 | — | identities | API-CUS-006, API-CUS-008 | UI-CUS-02 | AC-024 | AT-024 |
| FR-025 | Confirm addresses | 2 | BR-CUS-03 | addresses | API-CUS-015 | UI-CUS-03 | AC-025 | AT-025 ; TS-013 |
| FR-026 | Inspect addresses | 2 | — | addresses | API-CUS-011, API-CUS-013 | UI-CUS-03 | AC-026 | AT-026 |
| FR-027 | Index aliases | 2 | — | aliases | API-CUS-020 | UI-CUS-04 | AC-027 | AT-027 ; TS-014 |
| FR-028 | Inspect aliases | 2 | — | aliases | API-CUS-016, API-CUS-018 | UI-CUS-04 | AC-028 | AT-028 |
| FR-029 | Resolve duplicate cases | 2 | — | duplicate_cases | API-CUS-025 | UI-CUS-05 | AC-029 | AT-029 ; TS-015 |
| FR-030 | Inspect duplicate cases | 2 | — | duplicate_cases | API-CUS-021, API-CUS-023 | UI-CUS-05 | AC-030 | AT-030 |
| FR-031 | Verify companies | 2 | BR-SIT-01 | companies | API-SIT-005 | UI-SIT-01 | AC-031 | AT-031 ; TS-016 |
| FR-032 | Inspect companies | 2 | — | companies | API-SIT-001, API-SIT-003 | UI-SIT-01 | AC-032 | AT-032 |
| FR-033 | Check stores | 2 | BR-SIT-02 | stores | API-SIT-010 | UI-SIT-02 | AC-033 | AT-033 ; TS-017 |
| FR-034 | Inspect stores | 2 | — | stores | API-SIT-006, API-SIT-008 | UI-SIT-02 | AC-034 | AT-034 |
| FR-035 | Confirm site addresses | 2 | BR-SIT-03 | site_addresses | API-SIT-015 | UI-SIT-03 | AC-035 | AT-035 ; TS-018 |
| FR-036 | Inspect site addresses | 2 | — | site_addresses | API-SIT-011, API-SIT-013 | UI-SIT-03 | AC-036 | AT-036 |
| FR-037 | Apply site changes | 2 | — | site_changes | API-SIT-020 | UI-SIT-04 | AC-037 | AT-037 ; TS-019 |
| FR-038 | Inspect site changes | 2 | — | site_changes | API-SIT-016, API-SIT-018 | UI-SIT-04 | AC-038 | AT-038 |
| FR-039 | Complete site checks | 2 | — | site_checks | API-SIT-025 | UI-SIT-05 | AC-039 | AT-039 ; TS-020 |
| FR-040 | Inspect site checks | 2 | — | site_checks | API-SIT-021, API-SIT-023 | UI-SIT-05 | AC-040 | AT-040 |
| FR-041 | Open operation years | 2 | BR-APP-01 | operation_years | API-APP-005 | UI-APP-01 | AC-041 | AT-041 ; TS-021 |
| FR-042 | Inspect operation years | 2 | — | operation_years | API-APP-001, API-APP-003 | UI-APP-01 | AC-042 | AT-042 |
| FR-043 | Submit applications | 2 | BR-APP-02 | applications | API-APP-010 | UI-APP-02 | AC-043 | AT-043 ; TS-022 |
| FR-044 | Inspect applications | 2 | — | applications | API-APP-006, API-APP-008 | UI-APP-02 | AC-044 | AT-044 |
| FR-045 | Publish requirements | 2 | BR-APP-03 | requirements | API-APP-015 | UI-APP-03 | AC-045 | AT-045 ; TS-023 |
| FR-046 | Inspect requirements | 2 | — | requirements | API-APP-011, API-APP-013 | UI-APP-03 | AC-046 | AT-046 |
| FR-047 | Accept evidence | 2 | — | evidence | API-APP-020 | UI-APP-04 | AC-047 | AT-047 ; TS-024 |
| FR-048 | Inspect evidence | 2 | — | evidence | API-APP-016, API-APP-018 | UI-APP-04 | AC-048 | AT-048 |
| FR-049 | Freeze submissions | 2 | — | submissions | API-APP-024 | UI-APP-05 | AC-049 | AT-049 ; TS-025 |
| FR-050 | Inspect submissions | 2 | — | submissions | API-APP-021, API-APP-023 | UI-APP-05 | AC-050 | AT-050 |
| FR-051 | Claim assignments | 3 | BR-REV-01 | assignments | API-REV-005 | UI-REV-01 | AC-051 | AT-051 ; TS-026 |
| FR-052 | Inspect assignments | 3 | — | assignments | API-REV-001, API-REV-003 | UI-REV-01 | AC-052 | AT-052 |
| FR-053 | Raise findings | 3 | BR-REV-02 | findings | API-REV-010 | UI-REV-02 | AC-053 | AT-053 ; TS-027 |
| FR-054 | Inspect findings | 3 | — | findings | API-REV-006, API-REV-008 | UI-REV-02 | AC-054 | AT-054 |
| FR-055 | Close corrections | 3 | BR-REV-03 | corrections | API-REV-015 | UI-REV-03 | AC-055 | AT-055 ; TS-028 |
| FR-056 | Inspect corrections | 3 | — | corrections | API-REV-011, API-REV-013 | UI-REV-03 | AC-056 | AT-056 |
| FR-057 | Forward recommendations | 3 | — | recommendations | API-REV-020 | UI-REV-04 | AC-057 | AT-057 ; TS-029 |
| FR-058 | Inspect recommendations | 3 | — | recommendations | API-REV-016, API-REV-018 | UI-REV-04 | AC-058 | AT-058 |
| FR-059 | Authorize decisions | 3 | — | decisions | API-REV-024 | UI-REV-05 | AC-059 | AT-059 ; TS-030 |
| FR-060 | Inspect decisions | 3 | — | decisions | API-REV-021, API-REV-023 | UI-REV-05 | AC-060 | AT-060 |
| FR-061 | Reserve number series | 3 | BR-LIC-01 | number_series | API-LIC-005 | UI-LIC-01 | AC-061 | AT-061 ; TS-031 |
| FR-062 | Inspect number series | 3 | — | number_series | API-LIC-001, API-LIC-003 | UI-LIC-01 | AC-062 | AT-062 |
| FR-063 | Issue letters | 3 | BR-LIC-02 | letters | API-LIC-010 | UI-LIC-02 | AC-063 | AT-063 ; TS-032 |
| FR-064 | Inspect letters | 3 | — | letters | API-LIC-006, API-LIC-008 | UI-LIC-02 | AC-064 | AT-064 |
| FR-065 | Seal letter snapshots | 3 | BR-LIC-03 | letter_snapshots | API-LIC-014 | UI-LIC-03 | AC-065 | AT-065 ; TS-033 |
| FR-066 | Inspect letter snapshots | 3 | — | letter_snapshots | API-LIC-011, API-LIC-013 | UI-LIC-03 | AC-066 | AT-066 |
| FR-067 | Confirm voids | 3 | — | voids | API-LIC-019 | UI-LIC-04 | AC-067 | AT-067 ; TS-034 |
| FR-068 | Inspect voids | 3 | — | voids | API-LIC-015, API-LIC-017 | UI-LIC-04 | AC-068 | AT-068 |
| FR-069 | Link replacements | 3 | — | replacements | API-LIC-024 | UI-LIC-05 | AC-069 | AT-069 ; TS-035 |
| FR-070 | Inspect replacements | 3 | — | replacements | API-LIC-020, API-LIC-022 | UI-LIC-05 | AC-070 | AT-070 |
| FR-071 | Link renewals | 3 | BR-REN-01 | renewals | API-REN-005 | UI-REN-01 | AC-071 | AT-071 ; TS-036 |
| FR-072 | Inspect renewals | 3 | — | renewals | API-REN-001, API-REN-003 | UI-REN-01 | AC-072 | AT-072 |
| FR-073 | Check eligibility | 3 | BR-REN-02 | eligibility | API-REN-010 | UI-REN-02 | AC-073 | AT-073 ; TS-037 |
| FR-074 | Inspect eligibility | 3 | — | eligibility | API-REN-006, API-REN-008 | UI-REN-02 | AC-074 | AT-074 |
| FR-075 | Validate year links | 3 | BR-REN-03 | year_links | API-REN-015 | UI-REN-03 | AC-075 | AT-075 ; TS-038 |
| FR-076 | Inspect year links | 3 | — | year_links | API-REN-011, API-REN-013 | UI-REN-03 | AC-076 | AT-076 |
| FR-077 | Acknowledge renewal diffs | 3 | — | renewal_diffs | API-REN-020 | UI-REN-04 | AC-077 | AT-077 ; TS-039 |
| FR-078 | Inspect renewal diffs | 3 | — | renewal_diffs | API-REN-016, API-REN-018 | UI-REN-04 | AC-078 | AT-078 |
| FR-079 | Complete successions | 3 | — | successions | API-REN-025 | UI-REN-05 | AC-079 | AT-079 ; TS-040 |
| FR-080 | Inspect successions | 3 | — | successions | API-REN-021, API-REN-023 | UI-REN-05 | AC-080 | AT-080 |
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
| FR-141 | Data policies | 1 | BR-GOV-01 | data_policies | API-GOV-005, API-GOV-003 | UI-GOV-01 | AC-141 | AT-141 ; TS-071 |
| FR-142 | Data policies · Scope | 1 | BR-GOV-01 | data_policies | API-GOV-005, API-GOV-003 | UI-GOV-01 | AC-142 | AT-142 ; TS-071 |
| FR-143 | Residency rules | 1 | BR-GOV-02 | residency_rules | API-GOV-010, API-GOV-008 | UI-GOV-02 | AC-143 | AT-143 ; TS-072 |
| FR-144 | Residency rules · Continuity | 1 | BR-GOV-02 | residency_rules | API-GOV-010, API-GOV-008 | UI-GOV-02 | AC-144 | AT-144 ; TS-072 |
| FR-145 | Privacy cases | 1 | — | privacy_cases | API-GOV-015, API-GOV-013 | UI-GOV-03 | AC-145 | AT-145 ; TS-073 |
| FR-146 | Privacy cases · Policy check | 1 | — | privacy_cases | API-GOV-015, API-GOV-013 | UI-GOV-03 | AC-146 | AT-146 ; TS-073 |
| FR-147 | Disclosures | 1 | — | disclosures | API-GOV-019, API-GOV-018 | UI-GOV-04 | AC-147 | AT-147 ; TS-074 |
| FR-148 | Disclosures · Validation | 1 | — | disclosures | API-GOV-019, API-GOV-018 | UI-GOV-04 | AC-148 | AT-148 ; TS-074 |
| FR-149 | Erasure jobs | 1 | — | erasure_jobs | API-GOV-024, API-GOV-022 | UI-GOV-05 | AC-149 | AT-149 ; TS-075 |
| FR-150 | Erasure jobs · Audit | 1 | — | erasure_jobs | API-GOV-024, API-GOV-022 | UI-GOV-05 | AC-150 | AT-150 ; TS-075 |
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

<a id="section-appendix-c"></a>


## Appendix C. Database Data Dictionary Catalogue

The complete column-level data dictionary is Section 10.2 (80 tables). This catalogue indexes every table with its module, kind, column count and the number of the subsection that defines it.


| Table | Module | Kind | Specific columns | Defined in | Description |
|---|---|---|---|---|---|
| tenants | M01 Staff access | global | 2 | 10.2.1 | Tenants used to reserve an authority code across deployments within the same installation. |
| users | M01 Staff access | master | 5 | 10.2.2 | Users used to require verified enrolment before enabling a migrated account. |
| roles | M01 Staff access | master | 3 | 10.2.3 | Roles used to prevent combining intake and final authorization on one account. |
| grants | M01 Staff access | master | 5 | 10.2.4 | Grants used to withdraw a district grant at the configured local boundary. |
| sessions | M01 Staff access | master | 3 | 10.2.5 | Sessions used to invalidate refresh access on staff suspension. |
| provinces | M02 Administrative geography | master | 4 | 10.2.6 | Provinces used to retain source branch codes including leading zeros. |
| districts | M02 Administrative geography | master | 4 | 10.2.7 | Districts used to filter districts by the selected parent province. |
| communes | M02 Administrative geography | master | 4 | 10.2.8 | Communes used to reject a commune outside the selected district. |
| villages | M02 Administrative geography | master | 4 | 10.2.9 | Villages used to distinguish duplicate village names by commune and source ID. |
| geo_changes | M02 Administrative geography | master | 3 | 10.2.10 | Geo changes used to preserve issued address snapshots when a locality changes name. |
| customers | M03 Applicant register | master | 9 | 10.2.11 | Customers used to flag a future birth date without imposing an age threshold. |
| identities | M03 Applicant register | master | 3 | 10.2.12 | Identities used to compare normalized identity keys within the authority without exposing full numbers. |
| addresses | M03 Applicant register | master | 7 | 10.2.13 | Addresses used to maintain birth and current residence as independent paths. |
| aliases | M03 Applicant register | master | 3 | 10.2.14 | Aliases used to find alternate English spellings without replacing Khmer legal names. |
| duplicate_cases | M03 Applicant register | master | 3 | 10.2.15 | Duplicate cases used to require a recorded decision before linking suspected duplicates. |
| companies | M04 Business premises | master | 2 | 10.2.16 | Companies used to preserve the exact business name used on the application. |
| stores | M04 Business premises | master | 6 | 10.2.17 | Stores used to retain separate Khmer and English stall numbers. |
| site_addresses | M04 Business premises | master | 4 | 10.2.18 | Site addresses used to block certification when either required address rendering is absent. |
| site_changes | M04 Business premises | master | 3 | 10.2.19 | Site changes used to version relocation independently from the owner’s residence. |
| site_checks | M04 Business premises | master | 3 | 10.2.20 | Site checks used to record premises findings against the inspected location version. |
| operation_years | M05 Application intake | master | 5 | 10.2.21 | Operation years used to reject overlapping submission windows for the same licence year. |
| applications | M05 Application intake | doc | 5 | 10.2.22 | Applications used to require an open year and a store belonging to the applicant. |
| requirements | M05 Application intake | master | 3 | 10.2.23 | Requirements used to version separate new and renewal checklists. |
| evidence | M05 Application intake | master | 4 | 10.2.24 | Evidence used to bind a clean attachment to exactly one checklist position. |
| submissions | M05 Application intake | master | 3 | 10.2.25 | Submissions used to capture the submitted revision and prevent subsequent edits to it. |
| assignments | M06 Case review | master | 3 | 10.2.26 | Assignments used to allow only one active reviewer for a revision. |
| findings | M06 Case review | master | 4 | 10.2.27 | Findings used to block recommendation while any mandatory defect is open. |
| corrections | M06 Case review | master | 3 | 10.2.28 | Corrections used to require a response and a reviewer confirmation for each defect. |
| recommendations | M06 Case review | master | 3 | 10.2.29 | Recommendations used to bind the recommendation to the exact examined revision. |
| decisions | M06 Case review | master | 5 | 10.2.30 | Decisions used to require an independent approver and a reason for refusal. |
| number_series | M07 Licence letters | master | 4 | 10.2.31 | Number series used to allocate numbers atomically within the approved series. |
| letters | M07 Licence letters | doc | 13 | 10.2.32 | Letters used to issue once per approved decision and retain the original letter number on retry. |
| letter_snapshots | M07 Licence letters | master | 4 | 10.2.33 | Letter snapshots used to freeze names, premises, dates and both descriptions together. |
| voids | M07 Licence letters | master | 3 | 10.2.34 | Voids used to retain a cancelled number with its explanation and prohibit reuse. |
| replacements | M07 Licence letters | master | 3 | 10.2.35 | Replacements used to retain both letters when correcting a printed certificate. |
| renewals | M08 Annual renewal | doc | 3 | 10.2.36 | Renewals used to resolve the prior number to a single verified predecessor. |
| eligibility | M08 Annual renewal | master | 3 | 10.2.37 | Eligibility used to compare predecessor owner and store before renewal. |
| year_links | M08 Annual renewal | master | 3 | 10.2.38 | Year links used to require the target year to follow the predecessor year chronologically. |
| renewal_diffs | M08 Annual renewal | master | 4 | 10.2.39 | Renewal diffs used to highlight every changed bilingual premises field before submission. |
| successions | M08 Annual renewal | master | 3 | 10.2.40 | Successions used to preserve prior coverage until the successor is issued. |
| templates | M09 Document production | master | 5 | 10.2.41 | Templates used to distinguish new requests from renewal forms by template code. |
| certificates | M09 Document production | master | 4 | 10.2.42 | Certificates used to produce a certificate only from a sealed letter and approved layout. |
| receipts | M09 Document production | master | 7 | 10.2.43 | Receipts used to distinguish an acknowledgement from a payment receipt. |
| print_jobs | M09 Document production | master | 3 | 10.2.44 | Print jobs used to restrict printing to approved versions and record copy count. |
| reprints | M09 Document production | master | 3 | 10.2.45 | Reprints used to require a reason and mark duplicate copies visibly. |
| periods | M10 Monthly reporting | master | 3 | 10.2.46 | Periods used to use local month boundaries with an exclusive upper limit. |
| district_totals | M10 Monthly reporting | master | 5 | 10.2.47 | District totals used to group by the district captured at issue time. |
| monthly_rows | M10 Monthly reporting | master | 3 | 10.2.48 | Monthly rows used to assign stable descending sequence by source letter ID for legacy comparisons. |
| report_runs | M10 Monthly reporting | master | 6 | 10.2.49 | Report runs used to record filters and cutoff before producing district summaries. |
| exports | M10 Monthly reporting | master | 3 | 10.2.50 | Exports used to expire the download grant independently of the report. |
| batches | M11 Access migration | master | 3 | 10.2.51 | Batches used to recognize a previously staged Access snapshot by digest. |
| source_rows | M11 Access migration | master | 4 | 10.2.52 | Source rows used to separate zero status from a verified approval. |
| crosswalks | M11 Access migration | master | 3 | 10.2.53 | Crosswalks used to namespace each source key by table before assigning UUIDs. |
| exceptions | M11 Access migration | master | 3 | 10.2.54 | Exceptions used to quarantine a broken reference without inventing a customer. |
| reconciliations | M11 Access migration | master | 4 | 10.2.55 | Reconciliations used to balance imported and held rows for each source table. |
| events | M12 Oversight and retention | master | 6 | 10.2.56 | Events used to correlate a letter issue with decision and actor without logging national numbers. |
| access_reviews | M12 Oversight and retention | master | 3 | 10.2.57 | Access reviews used to flag grants retained after a division transfer. |
| holds | M12 Oversight and retention | master | 3 | 10.2.58 | Holds used to prevent disposal during an active records hold. |
| retention_rules | M12 Oversight and retention | master | 3 | 10.2.59 | Retention rules used to disable automatic deletion until a retention schedule is approved. |
| disposals | M12 Oversight and retention | master | 3 | 10.2.60 | Disposals used to recheck active holds immediately before removal. |
| jurisdictions | M13 Jurisdiction policies | master | 5 | 10.2.61 | Jurisdictions. Used to bind each office to one jurisdiction, reporting time zone and licensing authority. |
| policy_versions | M13 Jurisdiction policies | master | 9 | 10.2.62 | Policy versions. Used to require independent approval and a nonoverlapping half-open effective interval for each policy version. |
| licence_classes | M13 Jurisdiction policies | master | 6 | 10.2.63 | Licence classes. Used to resolve permitted activities, required evidence and renewal window from the selected licence class. |
| territories | M13 Jurisdiction policies | master | 6 | 10.2.64 | Territories. Used to support variable-depth administrative trees with a designated reporting level. |
| case_policies | M13 Jurisdiction policies | master | 6 | 10.2.65 | Case policies. Used to recheck policy validity when a pending application reaches decision or issue. |
| locale_packs | M14 Languages and formats | master | 5 | 10.2.66 | Locale packs. Used to validate an ordered interface fallback chain without loops and preserve draft values across language changes. |
| name_forms | M14 Languages and formats | master | 5 | 10.2.67 | Name forms. Used to store the verified full legal spelling for each applicable language without requiring two name parts. |
| format_profiles | M14 Languages and formats | master | 5 | 10.2.68 | Format profiles. Used to derive display dates from a civil date without moving the legal day when the viewer changes time zone. |
| currency_rules | M14 Languages and formats | master | 5 | 10.2.69 | Currency rules. Used to quantize optional payment receipts on the server under the active currency rule. |
| template_reviews | M14 Languages and formats | master | 5 | 10.2.70 | Template reviews. Used to require an approved proof for each mandatory document language and variant. |
| data_policies | M15 Privacy and data governance | master | 7 | 10.2.71 | Data policies. Used to associate each collected field with an approved purpose, role scope and retention trigger. |
| residency_rules | M15 Privacy and data governance | master | 5 | 10.2.72 | Residency rules. Used to apply approved location restrictions to primary storage, object copies, logs, queues and backups. |
| privacy_cases | M15 Privacy and data governance | master | 7 | 10.2.73 | Privacy cases. Used to verify the requester and compute the review deadline using the approved local calendar. |
| disclosures | M15 Privacy and data governance | master | 6 | 10.2.74 | Disclosures. Used to release only fields approved for the verified recipient through a short-lived grant. |
| erasure_jobs | M15 Privacy and data governance | master | 5 | 10.2.75 | Erasure jobs. Used to recheck the retention trigger and active holds immediately before deleting eligible personal data. |
| identity_providers | M16 Enterprise operations | master | 5 | 10.2.76 | Identity providers. Used to map a verified enterprise identity to an authority by provider and stable subject. |
| provisioning_events | M16 Enterprise operations | master | 7 | 10.2.77 | Provisioning events. Used to disable departed staff and terminate all sessions within the agreed revocation interval. |
| service_sites | M16 Enterprise operations | master | 6 | 10.2.78 | Service sites. Used to confirm residency eligibility and fence the previous writer before enabling a standby. |
| recovery_runs | M16 Enterprise operations | master | 5 | 10.2.79 | Recovery runs. Used to compare restored decisions, sealed payloads and series high-water values before reopening. |
| incident_records | M16 Enterprise operations | master | 6 | 10.2.80 | Incident records. Used to route service or privacy incidents to named responders under the authority response plan. |

<a id="section-appendix-d"></a>


## Appendix D. API Endpoint Inventory

The API exposes 393 endpoints across 80 resources. The table summarizes endpoints per module; full specifications are in Section 15.


| Module | Resources | Endpoints | ID range | Idempotent endpoints |
|---|---|---|---|---|
| M01 Staff access | tenants, users, roles, grants, sessions | 27 | API-IAM-001 – API-IAM-027 | 0 |
| M02 Administrative geography | provinces, districts, communes, villages, geo_changes | 25 | API-GEO-001 – API-GEO-025 | 0 |
| M03 Applicant register | customers, identities, addresses, aliases, duplicate_cases | 25 | API-CUS-001 – API-CUS-025 | 0 |
| M04 Business premises | companies, stores, site_addresses, site_changes, site_checks | 25 | API-SIT-001 – API-SIT-025 | 0 |
| M05 Application intake | operation_years, applications, requirements, evidence, submissions | 24 | API-APP-001 – API-APP-024 | 0 |
| M06 Case review | assignments, findings, corrections, recommendations, decisions | 24 | API-REV-001 – API-REV-024 | 0 |
| M07 Licence letters | number_series, letters, letter_snapshots, voids, replacements | 24 | API-LIC-001 – API-LIC-024 | 0 |
| M08 Annual renewal | renewals, eligibility, year_links, renewal_diffs, successions | 25 | API-REN-001 – API-REN-025 | 0 |
| M09 Document production | templates, certificates, receipts, print_jobs, reprints | 25 | API-DOC-001 – API-DOC-025 | 0 |
| M10 Monthly reporting | periods, district_totals, monthly_rows, report_runs, exports | 25 | API-RPT-001 – API-RPT-025 | 0 |
| M11 Access migration | batches, source_rows, crosswalks, exceptions, reconciliations | 24 | API-MIG-001 – API-MIG-024 | 0 |
| M12 Oversight and retention | events, access_reviews, holds, retention_rules, disposals | 23 | API-AUD-001 – API-AUD-023 | 0 |
| M13 Jurisdiction policies | jurisdictions, policy_versions, licence_classes, territories, case_policies | 25 | API-JUR-001 – API-JUR-025 | 0 |
| M14 Languages and formats | locale_packs, name_forms, format_profiles, currency_rules, template_reviews | 25 | API-LOC-001 – API-LOC-025 | 0 |
| M15 Privacy and data governance | data_policies, residency_rules, privacy_cases, disclosures, erasure_jobs | 24 | API-GOV-001 – API-GOV-024 | 0 |
| M16 Enterprise operations | identity_providers, provisioning_events, service_sites, recovery_runs, incident_records | 23 | API-OPS-001 – API-OPS-023 | 0 |

<a id="section-appendix-e"></a>


## Appendix E. UI Screen Inventory and Navigation Map

The sidebar hierarchy, screen inventory and routes are specified in Sections 14.1 and 14.3. The table below groups screens by top-level navigation entry.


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

<a id="section-appendix-f"></a>


## Appendix F. Optional receipt mapping

Illustrative only. No fee ledger was found. Disable this interface pending finance approval.

**Proposed clearing accounts**


| Code | Account | Type | Normal balance | Group |
|---|---|---|---|---|
| 100 | Cash | Asset | Dr | No |
| 200 | Collections pending allocation | Liability | Cr | No |


| Example | Transaction | Trigger and transaction boundary | Debit | Credit | Balanced | Notes |
|---|---|---|---|---|---|---|
| EX-01 | Illustrative USD receipt | Confirmed payment only | 100 Cash 10.00 | 200 Collections pending allocation 10.00 | Yes | No tax assumption. |

Deduplicate by receipt ID. Acknowledgements produce no entry.

<a id="section-appendix-g"></a>


## Appendix G. Document Numbering Conventions

qrygetnextletterno counts non-null letter numbers where status equals zero and adds one. The snapshot returns 115. qrycountlicence counts 114 IDs under the same filter. Neither count establishes the highest occupied number. Before opening the new series, check normalized collisions, gaps, prior allocations and the approved year reset policy. Preserve leading zeros. A void consumes its original slot.

<a id="section-appendix-h"></a>


## Appendix H. Business Document Status Transitions

Allowed transitions for every document table. Any other transition returns 409 INVALID_STATE. The `status` CHECK constraint of each table lists exactly these states.


| Document table | Module | Allowed transitions |
|---|---|---|
| applications | M05 Application intake | draft → submitted → reviewed → approved → issued; submitted → returned → submitted; reviewed → refused |
| letters | M07 Licence letters | pending → issued → superseded; issued → voided; imported → verified |
| renewals | M08 Annual renewal | draft → linked → checked → submitted → completed; submitted → refused |

![Applications lifecycle](MBL_figures_v2/state_applications.png)

*Figure 57. Applications lifecycle*

![Letters lifecycle](MBL_figures_v2/state_letters.png)

*Figure 58. Letters lifecycle*

![Renewals lifecycle](MBL_figures_v2/state_renewals.png)

*Figure 59. Renewals lifecycle*

<a id="section-appendix-i"></a>


## Appendix I. Sample Business Data and Transaction Scenarios

The following people and premises are fictional. Keo Vichea (កែវ វិជ្ជា) operates Lotus Exchange at stall 007 in D1. Chan Sreypov records a new 2027 request. After independent review and approval, a test series with last value 114 assigns 115. Printing twice creates a marked copy with the same number. A 2028 renewal references 115 and cannot be finalized until the holder and premises match.

In a separate test month D1 has seven new and three renewal letters. Its issued count is ten. Moving a holder to D2 later leaves the frozen D1 total at ten. A migration drill loads 112 letters and holds two missing parents for a total of 114.

<a id="section-appendix-j"></a>


## Appendix J. Environment Variable and Configuration Specifications


| Setting | Example | Validation |
|---|---|---|
| TZ | Asia/Phnom_Penh | Cambodia default. Resolve the case zone independently on API and worker |
| DEFAULT_LOCALE | km | Approved language tag for the office |
| DATABASE_URL | Secret reference | Reject privileged runtime role |
| STORAGE_BUCKET | private-licences | Reject anonymous reads |
| COLLECTIONS_ENABLED | false | Requires finance sign-off |
| ACCESS_IMPORT_ENABLED | false | Temporary migration window only |

<a id="section-appendix-k"></a>


## Appendix K. Business Document Templates


| Access object | Proposed output and sign-off test |
|---|---|
| rptrequestlicensenew | New application with identity, store and year. No previous reference. |
| rptrequestlicenseold | Renewal request with verified prior number and changed details. |
| rptcertificates and rptcertificates1 | Separate versioned layouts. Compare bilingual names, number, issue dates, premises and signature space with approved proofs. |
| rptreceipts | Confirm whether this acknowledges filing or payment before enabling any financial fields. |
| qrymonthlyreports and qrymonthlyreports1 | Compare district, order, holder and totals with restricted legacy print samples. |
| qrymonthlyreportdistricts and qrymonthlyreportsdistricts1 | Check district selection and page totals independently for each variant. |

<a id="section-appendix-l"></a>


## Appendix L. Data Migration and Reconciliation Plan


### Cambodia baseline and extraction

MoneyChangerBusiness 28122026.accdb contains 933 rows across the eight tables below. Recount at cutover. This is an inventory, not a migration result. Keep a restricted read-only backup. Extract allowlisted columns through a read-only driver and never import password values. Preserve permitted raw fields in restricted staging until acceptance.


### Interface crosswalk

frmlogin maps to staff sign-in. frmbg and frmmain map to the workspace. frmcustomers, frmcustomers1 and frmcustinfo map to applicant search and detail. frmletters maps to intake and issuance, frmrenew to renewal, and frmletterreports and frmreports to reporting. Validate the differences between similar forms during user testing.


### Report parity

qrymonthlyreports1 joins letters to customers on cid and to communes, districts and provinces through communekh, districtkh and provincekh respectively. These fields act as identifiers in the joins. Compare left-join exceptions before reproducing the inner-join view. The saved query filters status 0 and sorts by descending letter number. No month predicate appears in this query. Confirm the period selection in the form or report. qrymonthlyreports ranks by counting IDs greater than or equal to the current lid. Preserve that rank independently of display order.

The source calculates age by subtracting birth year from current year. A 1990 birth yields 36 in 2026 even before the birthday. Label this as legacy year difference. Suppress it outside approved comparison reports until the owner decides whether completed years are required.


### Load sequence and rollback

Load geography from province to village, then operating periods and disabled staff profiles. Link applicants and addresses before stores and letters. All 114 letters have status 0, a number and licence year. No oldletterno value is populated. Do not fabricate predecessor links. Reconcile loaded plus held counts and compare sampled bilingual outputs. If reconciliation fails before launch, keep Access authoritative. After a live write, freeze both systems and reconcile new numbers and decisions before any return to Access.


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

<a id="section-appendix-m"></a>


## Appendix M. Outstanding Stakeholder Decisions and Assumptions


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


### Global release decision

All decisions remain pending. The sample countries, dates, test values and response times are configuration examples or proposed service targets. The specification does not establish regulatory compliance, accessibility conformance or production certification. Record each jurisdiction’s evidence and approval separately.

<a id="section-appendix-n"></a>


## Appendix N. Requirements Coverage Summary and Quality Control Report


### N.1 Coverage Summary (actual counts generated from the registry)


| Item | Count |
|---|---|
| Modules | 16 |
| Functional requirements (total) | 160 |
| — Mandatory | 160 |
| — Optional | 0 |
| Business rules | 44 |
| Non-functional requirements | 52 |
| Security requirements | 41 |
| Localization requirements | 4 |
| Database tables | 80 |
| Database columns (table-specific) | 354 |
| API resources | 80 |
| API endpoints | 393 |
| Permission codes | 311 |
| Roles | 12 |
| UI screens | 81 |
| Wireframes | 16 |
| Business workflows | 16 |
| Reports | 19 |
| Acceptance criteria (FR + NFR + SEC) | 253 |
| Given-When-Then test scenarios | 80 |
| Acceptance test cases (AT, one per FR) | 160 |
| Conditional receipt export (all balanced) | 1 |
| Integration requirements | 6 |
| Diagrams (rendered) | 63 |
| Mandatory FRs with explicit GWT scenarios | 100 |
| Mandatory FRs without a UI screen (backend-only) | 0 |


### N.2 Internal Consistency Checks

The checks below were executed automatically by the document generator before export. "FAIL" items, if any, are listed with detail and are tracked in Appendix M.


| Check | Result | Detail |
|---|---|---|
| All foreign keys reference defined tables | Pass |  |
| No FLOAT/DOUBLE/REAL types in data dictionary | Pass |  |
| Monetary columns use exact NUMERIC types | Pass |  |
| Every document table has defined status transitions (Appendix H) | Pass |  |
| State diagram state_applications uses only statuses defined for applications | Pass |  |
| State diagram state_letters uses only statuses defined for letters | Pass |  |
| State diagram state_renewals uses only statuses defined for renewals | Pass |  |
| Resource table exists (80 items) | Pass |  |
| Every API permission code is granted to at least one role in the matrix | Pass |  |
| Business rule IDs unique | Pass | 44 rules |
| All API references in FRs resolve to defined endpoints | Pass | [] |
| All table references in FRs exist in the data dictionary | Pass | [] |
| All business-rule references in FRs exist | Pass | [] |
| FR IDs unique and sequential | Pass |  |
| All mandatory FRs use "The system shall" | Pass |  |
| All 16 modules have functional requirements | Pass |  |
| Every UI screen maps to at least one backend endpoint | Pass |  |
| All test-scenario traces resolve to endpoints or business rules | Pass | [] |
| Workflow WF-01 API references resolve | Pass |  |
| Workflow WF-01 traces to at least one FR | Pass |  |
| Workflow WF-02 API references resolve | Pass |  |
| Workflow WF-02 traces to at least one FR | Pass |  |
| Workflow WF-03 API references resolve | Pass |  |
| Workflow WF-03 traces to at least one FR | Pass |  |
| Workflow WF-04 API references resolve | Pass |  |
| Workflow WF-04 traces to at least one FR | Pass |  |
| Workflow WF-05 API references resolve | Pass |  |
| Workflow WF-05 traces to at least one FR | Pass |  |
| Workflow WF-06 API references resolve | Pass |  |
| Workflow WF-06 traces to at least one FR | Pass |  |
| Workflow WF-07 API references resolve | Pass |  |
| Workflow WF-07 traces to at least one FR | Pass |  |
| Workflow WF-08 API references resolve | Pass |  |
| Workflow WF-08 traces to at least one FR | Pass |  |
| Workflow WF-09 API references resolve | Pass |  |
| Workflow WF-09 traces to at least one FR | Pass |  |
| Workflow WF-10 API references resolve | Pass |  |
| Workflow WF-10 traces to at least one FR | Pass |  |
| Workflow WF-11 API references resolve | Pass |  |
| Workflow WF-11 traces to at least one FR | Pass |  |
| Workflow WF-12 API references resolve | Pass |  |
| Workflow WF-12 traces to at least one FR | Pass |  |
| Workflow WF-13 API references resolve | Pass |  |
| Workflow WF-13 traces to at least one FR | Pass |  |
| Workflow WF-14 API references resolve | Pass |  |
| Workflow WF-14 traces to at least one FR | Pass |  |
| Workflow WF-15 API references resolve | Pass |  |
| Workflow WF-15 traces to at least one FR | Pass |  |
| Workflow WF-16 API references resolve | Pass |  |
| Workflow WF-16 traces to at least one FR | Pass |  |
| All Conditional receipt export are balanced (Σ debit = Σ credit) | Pass | 1 examples checked |
| Every table appears in at least one module ERD | Pass |  |
| All ERD entities are defined tables | Pass |  |
| Every table appears exactly once in Section 10.2 | Pass |  |
| All report source tables are defined | Pass | [] |
| Every mandatory FR has an acceptance criterion | Pass |  |
| Every mandatory FR has an acceptance test case (AT) in the RTM | Pass | 160 AT cases |
| Every business rule is referenced by at least one FR or test | Pass |  |
| Every FR ID referenced in the document exists | Pass |  |
| Every API ID referenced in the document exists | Pass |  |
| Every business rule ID referenced in the document exists | Pass |  |
| Every UI screen ID referenced exists | Pass |  |
| Every test scenario ID referenced exists | Pass |  |
| Declared coverage counts equal registry counts | Pass | FR 160, BR 44, tables 80, endpoints 393, screens 81, workflows 16, reports 19, TS 80 |


### N.3 Backend-Only Requirements

These mandatory requirements have no dedicated screen because they are enforced in the backend or by infrastructure; they are verified through API and integration tests: .

<a id="section-appendix-o"></a>


## Appendix O. Mermaid Diagram Source

The rendered figures in this document were produced from the Mermaid definitions below. Keep them under version control with the requirement registry and re-render when the specification changes. Wireframes are produced from HTML mock-ups and are not Mermaid diagrams.


### O.context — System context of the Money Changer Business Licensing System

```mermaid

flowchart TB

A["Applicant at counter"] --> B["Staff workspace"]

I["Enterprise identity provider"] --> B

B --> C["Authority and territory access check"]

P["Approved jurisdiction policy"] --> C

C --> R["Case register"]

R --> T["Signed print layouts"]

R --> V["Privacy and retention controls"]

R --> M["Territorial reports"]

```


### O.modules — Module dependency map

```mermaid

flowchart TB

O["Enterprise operations"] --> I["Staff access"]

I --> J["Jurisdiction policies"]

J --> G["Geography and premises"]

J --> L["Languages and formats"]

G --> C["Applicants and intake"]

M["Access migration"] --> C

C --> D["Review and approval"]

D --> E["Licence letters"]

E --> N["Renewal"]

N --> C

L --> P["Document production"]

E --> P

E --> R["Monthly reporting"]

R --> V["Privacy and oversight"]

```


### O.erd_core — Conceptual ERD of core entities

```mermaid

erDiagram

customers ||--o{ companies : ""

companies ||--o{ stores : ""

customers ||--o{ applications : ""

stores ||--o{ applications : ""

applications ||--o{ submissions : ""

submissions ||--o{ assignments : ""

assignments ||--o{ recommendations : ""

recommendations ||--o{ decisions : ""

decisions |o--o{ letters : ""

customers |o--o{ letters : ""

stores |o--o{ letters : ""

applications ||--o{ renewals : ""

letters ||--o{ renewals : ""

letters ||--o{ certificates : ""

```


### O.erd_02 — ERD — Staff access

```mermaid

erDiagram

tenants ||--o{ users : ""

tenants ||--o{ roles : ""

users ||--o{ grants : ""

roles ||--o{ grants : ""

users ||--o{ sessions : ""

```


### O.erd_03 — ERD — Administrative geography

```mermaid

erDiagram

provinces ||--o{ districts : ""

districts ||--o{ communes : ""

communes ||--o{ villages : ""

villages ||--o{ geo_changes : ""

```


### O.erd_04 — ERD — Applicant register

```mermaid

erDiagram

customers ||--o{ identities : ""

customers ||--o{ addresses : ""

customers ||--o{ aliases : ""

customers ||--o{ duplicate_cases : ""

```


### O.erd_05 — ERD — Business premises

```mermaid

erDiagram

companies ||--o{ stores : ""

stores ||--o{ site_addresses : ""

stores ||--o{ site_changes : ""

stores ||--o{ site_checks : ""

```


### O.erd_06 — ERD — Application intake

```mermaid

erDiagram

operation_years ||--o{ applications : ""

operation_years ||--o{ requirements : ""

applications ||--o{ evidence : ""

requirements ||--o{ evidence : ""

applications ||--o{ submissions : ""

```


### O.erd_07 — ERD — Case review

```mermaid

erDiagram

assignments ||--o{ findings : ""

findings ||--o{ corrections : ""

assignments ||--o{ recommendations : ""

recommendations ||--o{ decisions : ""

```


### O.erd_08 — ERD — Licence letters

```mermaid

erDiagram

number_series |o--o{ letters : ""

letters ||--o{ letter_snapshots : ""

letters ||--o{ voids : ""

letters ||--o{ replacements : ""

```


### O.erd_09 — ERD — Annual renewal

```mermaid

erDiagram

renewals ||--o{ eligibility : ""

renewals ||--o{ year_links : ""

renewals ||--o{ renewal_diffs : ""

renewals ||--o{ successions : ""

```


### O.erd_10 — ERD — Document production

```mermaid

erDiagram

templates ||--o{ certificates : ""

templates ||--o{ print_jobs : ""

print_jobs ||--o{ reprints : ""

```


### O.erd_11 — ERD — Monthly reporting

```mermaid

erDiagram

periods ||--o{ district_totals : ""

periods ||--o{ monthly_rows : ""

periods ||--o{ report_runs : ""

report_runs ||--o{ exports : ""

```


### O.erd_12 — ERD — Access migration

```mermaid

erDiagram

batches ||--o{ source_rows : ""

source_rows ||--o{ crosswalks : ""

source_rows ||--o{ exceptions : ""

batches ||--o{ reconciliations : ""

```


### O.erd_13 — ERD — Oversight and retention

```mermaid

erDiagram

retention_rules ||--o{ disposals : ""

```


### O.erd_14 — ERD — Jurisdiction policies

```mermaid

erDiagram

jurisdictions ||--o{ policy_versions : ""

policy_versions ||--o{ licence_classes : ""

jurisdictions ||--o{ territories : ""

licence_classes ||--o{ case_policies : ""

policy_versions ||--o{ case_policies : ""

```


### O.erd_15 — ERD — Languages and formats

```mermaid

erDiagram

locale_packs ||--o{ template_reviews : ""

```


### O.erd_16 — ERD — Privacy and data governance

```mermaid

erDiagram

privacy_cases ||--o{ disclosures : ""

privacy_cases ||--o{ erasure_jobs : ""

```


### O.erd_17 — ERD — Enterprise operations

```mermaid

erDiagram

identity_providers ||--o{ provisioning_events : ""

service_sites ||--o{ recovery_runs : ""

```


### O.three_tier — Three-tier architecture with modular monolith backend

```mermaid

flowchart TB

N0["Next.js staff client"] --> N1["FastAPI policy and validation"] --> N2["PostgreSQL records and transactional outbox"]

```


### O.deploy — Docker deployment architecture

```mermaid

flowchart TB

A["TLS ingress"] --> B["Stateless web and API replicas"]

B --> C["Scoped PostgreSQL writer"]

B --> D["Regional queue and print workers"]

D --> E["Private regional object storage"]

C --> F["Eligible standby"]

C --> G["Encrypted recovery archive"]

E --> G

H["Residency and writer checks"] --> F

H --> G

```


### O.auth — Authentication and token sequence

```mermaid

sequenceDiagram

Staff->>Web: Select authority

Web->>Provider: Request sign-in and MFA

Provider-->>Web: Return authorization result

Web->>API: Exchange verified identity

API->>Registry: Resolve issuer, subject and active grants

Registry-->>API: Return authority and territorial scope

API-->>Web: Establish limited session or deny access

```


### O.posting — Atomic issue

```mermaid

sequenceDiagram

Officer->>API: Issue approved decision

API->>DB: Lock series and validate decision

API->>DB: Write number, snapshot and audit

API-->>Officer: Commit before releasing print job

```


### O.wf_processIAM — Lifecycle

```mermaid

flowchart TB

N0["Register the applicant and confirm store location."] --> N1["Choose new or renewal and verify the prior number for renewals."] --> N2["Submit evidence and resolve findings."] --> N3["Obtain an independent decision and issue the numbered letter."] --> N4["Seal the certificate, log printing and reconcile the monthly district count."]

```


### O.wf_processGEO — Administrative geography

```mermaid

flowchart TB

N0["Retain source branch codes including leading zeros."] --> N1["Filter districts by the selected parent province."] --> N2["Reject a commune outside the selected district."] --> N3["Distinguish duplicate village names by commune and source id."] --> N4["Preserve issued address snapshots when a locality changes name."]

```


### O.wf_processCUS — Applicant register

```mermaid

flowchart TB

N0["Flag a future birth date without imposing an age threshold."] --> N1["Compare normalized identity keys within the authority without exposing full numbers."] --> N2["Maintain birth and current residence as independent paths."] --> N3["Find alternate english spellings without replacing khmer legal names."] --> N4["Require a recorded decision before linking suspected duplicates."]

```


### O.wf_processSIT — Business premises

```mermaid

flowchart TB

N0["Preserve the exact business name used on the application."] --> N1["Retain separate khmer and english stall numbers."] --> N2["Block certification when either required address rendering is absent."] --> N3["Version relocation independently from the owner’s residence."] --> N4["Record premises findings against the inspected location version."]

```


### O.wf_processAPP — Application intake

```mermaid

flowchart TB

N0["Reject overlapping submission windows for the same licence year."] --> N1["Require an open year and a store belonging to the applicant."] --> N2["Version separate new and renewal checklists."] --> N3["Bind a clean attachment to exactly one checklist position."] --> N4["Capture the submitted revision and prevent subsequent edits to it."]

```


### O.wf_processREV — Case review

```mermaid

flowchart TB

N0["Allow only one active reviewer for a revision."] --> N1["Block recommendation while any mandatory defect is open."] --> N2["Require a response and a reviewer confirmation for each defect."] --> N3["Bind the recommendation to the exact examined revision."] --> N4["Require an independent approver and a reason for refusal."]

```


### O.wf_processLIC — Licence letters

```mermaid

flowchart TB

N0["Allocate numbers atomically within the approved series."] --> N1["Issue once per approved decision and retain the original letter number on retry."] --> N2["Freeze names, premises, dates and both descriptions together."] --> N3["Retain a cancelled number with its explanation and prohibit reuse."] --> N4["Retain both letters when correcting a printed certificate."]

```


### O.wf_processREN — Annual renewal

```mermaid

flowchart TB

N0["Resolve the prior number to a single verified predecessor."] --> N1["Compare predecessor owner and store before renewal."] --> N2["Require the target year to follow the predecessor year chronologically."] --> N3["Highlight every changed bilingual premises field before submission."] --> N4["Preserve prior coverage until the successor is issued."]

```


### O.wf_processDOC — Document production

```mermaid

flowchart TB

N0["Distinguish new requests from renewal forms by template code."] --> N1["Produce a certificate only from a sealed letter and approved layout."] --> N2["Distinguish an acknowledgement from a payment receipt."] --> N3["Restrict printing to approved versions and record copy count."] --> N4["Require a reason and mark duplicate copies visibly."]

```


### O.wf_processRPT — Monthly reporting

```mermaid

flowchart TB

N0["Use local month boundaries with an exclusive upper limit."] --> N1["Group by the district captured at issue time."] --> N2["Assign stable descending sequence by source letter id for legacy comparisons."] --> N3["Record filters and cutoff before producing district summaries."] --> N4["Expire the download grant independently of the report."]

```


### O.wf_processMIG — Access migration

```mermaid

flowchart TB

N0["Recognize a previously staged access snapshot by digest."] --> N1["Separate zero status from a verified approval."] --> N2["Namespace each source key by table before assigning uuids."] --> N3["Quarantine a broken reference without inventing a customer."] --> N4["Balance imported and held rows for each source table."]

```


### O.wf_processAUD — Oversight and retention

```mermaid

flowchart TB

N0["Correlate a letter issue with decision and actor without logging national numbers."] --> N1["Flag grants retained after a division transfer."] --> N2["Prevent disposal during an active records hold."] --> N3["Disable automatic deletion until a retention schedule is approved."] --> N4["Recheck active holds immediately before removal."]

```


### O.wf_globalJUR — Publish an authority profile

```mermaid

flowchart TB

N0["Select the office, authority and zone."] --> N1["Define effective dates and configure licence classes."] --> N2["Check territorial paths and attach the approved legal review."] --> N3["Have an independent approver ratify the version."] --> N4["Resolve a test case and activate the office only after passing release gates."]

```


### O.wf_globalLOC — Release a translated certificate

```mermaid

flowchart TB

N0["Select required languages and reading direction."] --> N1["Load verified names and date formats."] --> N2["Preview the currency and calendar fixtures."] --> N3["Produce proofs for every official document variant."] --> N4["Record a registrar signature and publish the language revision."]

```


### O.wf_globalGOV — Handle a personal data request

```mermaid

flowchart TB

N0["Verify the request and the processing purpose."] --> N1["Locate subject records within permitted regions."] --> N2["Calculate the response deadline and record the decision."] --> N3["Release approved fields or schedule eligible erasure."] --> N4["Log delivery or disposal and list deferred items."]

```


### O.wf_globalOPS — Recover an authority service

```mermaid

flowchart TB

N0["Declare the incident and pause issue writes."] --> N1["Check residency and fence the failed writer."] --> N2["Promote the eligible standby and restore the last checkpoint."] --> N3["Reconcile users, series, snapshots and deletion records."] --> N4["Reopen after dual confirmation and notify the incident owner."]

```


### O.nav — Application navigation map (top-level sidebar groups)

```mermaid

flowchart LR

APP["MBL"]

APP --> N0["Staff access"]

APP --> N1["Administrative geography"]

APP --> N2["Applicant register"]

APP --> N3["Business premises"]

APP --> N4["Application intake"]

APP --> N5["Case review"]

APP --> N6["Licence letters"]

APP --> N7["Annual renewal"]

APP --> N8["Document production"]

APP --> N9["Monthly reporting"]

APP --> N10["Access migration"]

APP --> N11["Oversight and retention"]

APP --> N13["Jurisdiction policies"]

APP --> N14["Languages and formats"]

APP --> N15["Privacy and data governance"]

APP --> N16["Enterprise operations"]

```


### O.state_applications — Applications lifecycle

```mermaid

stateDiagram-v2

draft --> submitted

submitted --> reviewed

reviewed --> approved

approved --> issued

submitted --> returned

returned --> submitted

reviewed --> refused

```


### O.state_letters — Letters lifecycle

```mermaid

stateDiagram-v2

pending --> issued

issued --> superseded

issued --> voided

imported --> verified

```


### O.state_renewals — Renewals lifecycle

```mermaid

stateDiagram-v2

draft --> linked

linked --> checked

checked --> submitted

submitted --> completed

submitted --> refused

```

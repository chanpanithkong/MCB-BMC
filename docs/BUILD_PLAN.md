# Build plan — Money Changer Business Licensing System (MBL)

Order: platform foundation (done by the template) → modules phase by phase, respecting `Depends on`.
Inside a phase build master-data modules before transactional ones.

## Phase 1 (built; FR-158, replay of print jobs, came with phase 4)
- [x] **M01 Staff access** — depends on: None; type: Core; brief: `docs/srs/modules/M01-*.md`
- [x] **M02 Administrative geography** — depends on: IAM; type: Core; brief: `docs/srs/modules/M02-*.md`
- [x] **M11 Access migration** — depends on: IAM, GEO; type: Core; brief: `docs/srs/modules/M11-*.md`
- [x] **M12 Oversight and retention** — depends on: IAM; type: Core; brief: `docs/srs/modules/M12-*.md`
- [x] **M13 Jurisdiction policies** — depends on: IAM, AUD; type: Core; brief: `docs/srs/modules/M13-*.md`
- [x] **M14 Languages and formats** — depends on: JUR, IAM; type: Core; brief: `docs/srs/modules/M14-*.md`
- [x] **M15 Privacy and data governance** — depends on: JUR, IAM; type: Core; brief: `docs/srs/modules/M15-*.md`
- [x] **M16 Enterprise operations** — depends on: JUR, IAM; type: Core; brief: `docs/srs/modules/M16-*.md`

## Phase 2 (built)
- [x] **M03 Applicant register** — depends on: GEO; type: Core; brief: `docs/srs/modules/M03-*.md`
- [x] **M04 Business premises** — depends on: CUS; type: Core; brief: `docs/srs/modules/M04-*.md`
- [x] **M05 Application intake** — depends on: SIT; type: Core; brief: `docs/srs/modules/M05-*.md`

## Phase 3 (built)
- [x] **M06 Case review** — depends on: APP; type: Core; brief: `docs/srs/modules/M06-*.md`
- [x] **M07 Licence letters** — depends on: REV; type: Core; brief: `docs/srs/modules/M07-*.md`
- [x] **M08 Annual renewal** — depends on: LIC; type: Core; brief: `docs/srs/modules/M08-*.md`

## Phase 4 (built)
- [x] **M09 Document production** — depends on: LIC; type: Core; brief: `docs/srs/modules/M09-*.md`
- [x] **M10 Monthly reporting** — depends on: LIC; type: Core; brief: `docs/srs/modules/M10-*.md`


"""Registers and reports of the SRS (Section 17): RPT-01 to 19. Every one keeps to the rights of the reader."""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Awaitable, Callable, Optional

from sqlalchemy import select

from app.core.deps import CurrentUser
from app.models.auth import Tenant, User
from app.models.base import as_utc, utc_now
from app.models.geography import District, Province
from app.models.jurisdiction import Jurisdiction, LicenceClass, PolicyVersion
from app.models.languages import LocalePack, TemplateReview
from app.models.licensing import Assignment, Company, Customer, Letter, NumberSeries, OperationYear, Renewal, Template
from app.models.migration import Batch
from app.models.operations import RecoveryRun, ServiceSite
from app.models.oversight import Event
from app.models.privacy import Disclosure, PrivacyCase
from app.models.reporting import DistrictTotal, MonthlyRow, Period, ReportRun
from app.services.documents import font_digest, holder_page
from app.resources.applicants import name_of as applicant_name
from app.services.engine import RESOURCES, knows_applicants, visible
from app.services.holder_list import holders
from app.services.policy import day_start

Rows = list[list[Any]]


@dataclass
class Report:
    code: str
    title: str
    module: str
    columns: list[str]
    run: Callable[..., Awaitable[Rows]]
    note: str = ""
    personal: bool = False                                          # only for people who may see applicants
    by_district: bool = False
    page: Optional[Callable[..., bytes]] = None                    # a page of its own instead of the plain table

    def allowed(self, me: CurrentUser) -> bool:
        return me.has_permission(self.module, "V") and (not self.personal or knows_applicants(me))


def _span(stmt, column, start, end, me):
    return stmt.where(column >= day_start(start, me.zone), column < day_start(end + timedelta(days=1), me.zone))


def _time(value, me: CurrentUser) -> str:
    return as_utc(value).astimezone(me.zone).strftime("%Y-%m-%d %H:%M") if value else ""


async def _access(db, me, start: date, end: date) -> Rows:
    stmt = select(Tenant).order_by(Tenant.office_code)
    if not me.user.is_installation_admin:
        stmt = stmt.where(Tenant.id == me.tenant.id)
    return [[str(t.id), t.office_code, t.office_name] for t in (await db.execute(_span(stmt, Tenant.created_at, start, end, me))).scalars()]


async def _geography(db, me, start, end) -> Rows:
    return [[str(r.id), me.tenant.office_code, r.branch_code, r.name_kh, r.name_en] for r in (await db.execute(_span(select(Province).order_by(Province.branch_code), Province.created_at, start, end, me))).scalars()]


async def _migration(db, me, start, end) -> Rows:
    return [[str(r.id), me.tenant.office_code, r.file_digest, _time(r.captured_at, me)] for r in (await db.execute(_span(select(Batch).order_by(Batch.captured_at), Batch.created_at, start, end, me))).scalars()]


async def _oversight(db, me, start, end) -> Rows:
    rows = (await db.execute(_span(select(Event).order_by(Event.seq_no.desc()).limit(20000), Event.occurred_at, start, end, me))).scalars()
    return [[str(r.id), me.tenant.office_code, r.actor_ref, r.event_type, r.object_ref, _time(r.occurred_at, me)] for r in rows]


async def _coverage(db, me, start, end) -> Rows:
    """At the end of the chosen period: exactly one ratified version per office and class, anything else is a gap."""
    at = min(day_start(end + timedelta(days=1), me.zone) - timedelta(seconds=1), max(utc_now(), day_start(end, me.zone)))
    people = {u.id: u.username for u in (await db.execute(select(User))).scalars()}
    rows: Rows = []
    for office in (await db.execute(select(Jurisdiction).order_by(Jurisdiction.office_ref))).scalars():
        policies = {p.id: p for p in (await db.execute(select(PolicyVersion).where(PolicyVersion.jurisdiction_id == office.id))).scalars()}
        classes = (await db.execute(select(LicenceClass).where(LicenceClass.policy_version_id.in_(list(policies))))).scalars().all() if policies else []
        for code in sorted({c.class_code for c in classes}) or ["-"]:
            live = [p for p in (policies[c.policy_version_id] for c in classes if c.class_code == code) if p.state == "RATIFIED" and as_utc(p.effective_at) <= at and (p.ends_at is None or as_utc(p.ends_at) > at)]
            gap = "" if len(live) == 1 else f"{len(live)} active"
            for p in live or [None]:
                rows.append([office.office_ref, code, p.version_no if p else "", _time(p.effective_at, me) if p else "", _time(p.ends_at, me) if p else "", people.get(p.approver_id, "") if p else "", gap])
    return rows


async def _readiness(db, me, start, end) -> Rows:
    people = {u.id: u.username for u in (await db.execute(select(User))).scalars()}
    tags = {p.id: p.language_tag for p in (await db.execute(select(LocalePack))).scalars()}
    reviews = (await db.execute(select(TemplateReview).order_by(TemplateReview.created_at.desc()))).scalars().all()
    rows: Rows = []
    for t in (await db.execute(select(Template).order_by(Template.form_kind, Template.variant, Template.locale, Template.revision_no))).scalars():
        r = next((r for r in reviews if r.template_id == t.id and r.state == "SIGNED"), next((r for r in reviews if r.template_id == t.id), None))
        state = "MISSING" if r is None else "OUTDATED FONT" if r.state == "SIGNED" and r.font_digest != font_digest() else r.state
        rows.append([t.form_kind, t.variant, t.revision_no, tags.get(r.locale_pack_id, t.locale) if r else t.locale, r.font_digest[:16] if r and r.font_digest else "", state, people.get(r.reviewer_id, "") if r else ""])
    return rows


async def _privacy(db, me, start, end) -> Rows:
    rows: Rows = []
    for c in (await db.execute(_span(select(PrivacyCase).order_by(PrivacyCase.deadline_at), PrivacyCase.deadline_at, start, end, me))).scalars():
        grant = (await db.execute(select(Disclosure.expires_at).where(Disclosure.privacy_case_id == c.id, Disclosure.expires_at.is_not(None)).order_by(Disclosure.expires_at.desc()).limit(1))).scalar_one_or_none()
        rows.append([str(c.id), c.request_type, _time(c.deadline_at, me), c.state, c.decision_ref or "", _time(grant, me)])
    return rows


async def _recovery(db, me, start, end) -> Rows:
    rows: Rows = []
    for r, s in (await db.execute(_span(select(RecoveryRun, ServiceSite).join(ServiceSite, ServiceSite.id == RecoveryRun.service_site_id).order_by(RecoveryRun.started_at.desc()), RecoveryRun.started_at, start, end, me))).all():
        minutes = round((as_utc(r.restored_at) - as_utc(r.started_at)).total_seconds() / 60) if r.restored_at else ""
        rows.append([s.region_code, r.checkpoint_ref, s.fence_epoch, minutes, r.evidence_ref, r.state, len(r.differences or [])])
    return rows


async def _customers(db, me, start, end) -> Rows:
    return [[str(r.id), me.tenant.office_code, *(getattr(r, n) or "" for n in ("family_kh", "given_kh", "family_en", "given_en")), str(r.dob or ""), r.gender or "", r.nationality or "", r.phone or ""]
            for r in (await db.execute(_span(select(Customer).order_by(Customer.created_at), Customer.created_at, start, end, me))).scalars()]


async def _companies(db, me, start, end) -> Rows:
    rows = (await db.execute(_span(select(Company, Customer).join(Customer, Customer.id == Company.customer_id).order_by(Company.created_at), Company.created_at, start, end, me))).all()
    return [[str(c.id), me.tenant.office_code, applicant_name(p) if knows_applicants(me) else f"#{str(p.id)[:8]}", c.trading_name] for c, p in rows]


async def _years(db, me, start, end) -> Rows:
    return [[str(r.id), me.tenant.office_code, r.year_value, str(r.opens_on), str(r.closes_on), r.state] for r in (await db.execute(_span(select(OperationYear).order_by(OperationYear.year_value, OperationYear.opens_on), OperationYear.created_at, start, end, me))).scalars()]


async def _assignments(db, me, start, end) -> Rows:
    stmt = select(Assignment, User.username).outerjoin(User, User.id == Assignment.user_id).order_by(Assignment.due_on, Assignment.created_at)
    return [[str(a.id), me.tenant.office_code, f"#{str(a.submission_id)[:8]}", name or "", str(a.due_on), a.state] for a, name in (await db.execute(_span(stmt, Assignment.created_at, start, end, me))).all()]


async def _series(db, me, start, end) -> Rows:
    stmt = select(NumberSeries, OperationYear.year_value).join(OperationYear, OperationYear.id == NumberSeries.operation_year_id).order_by(OperationYear.year_value, NumberSeries.prefix)
    return [[str(s.id), me.tenant.office_code, year, s.prefix, s.last_value, s.state] for s, year in (await db.execute(_span(stmt, NumberSeries.created_at, start, end, me))).all()]


async def _renewals(db, me, start, end) -> Rows:
    return [[str(r.id), me.tenant.office_code, r.old_letter_no, f"#{str(r.application_id)[:8]}", r.state] for r in (await db.execute(_span(select(Renewal).order_by(Renewal.created_at), Renewal.created_at, start, end, me))).scalars()]


async def _templates(db, me, start, end) -> Rows:
    return [[str(t.id), me.tenant.office_code, t.form_kind, t.variant, t.locale, t.revision_no, t.state] for t in (await db.execute(_span(select(Template).order_by(Template.form_kind, Template.variant, Template.locale, Template.revision_no), Template.created_at, start, end, me))).scalars()]


def _months(stmt, start: date, end: date):
    """Months that begin in the chosen time, whenever they were written."""
    return stmt.where(Period.starts_on >= start.replace(day=1), Period.starts_on <= end)


async def _periods(db, me, start, end) -> Rows:
    return [[str(p.id), me.tenant.office_code, str(p.starts_on), str(p.ends_on), p.state] for p in (await db.execute(_months(select(Period).order_by(Period.starts_on), start, end))).scalars()]


async def _totals(db, me, start, end) -> Rows:
    stmt = visible(RESOURCES["district-totals"], me).add_columns(Period.starts_on, District.district_code, District.name_kh, District.name_en).join(Period, Period.id == DistrictTotal.period_id).outerjoin(District, District.id == DistrictTotal.district_id).order_by(Period.starts_on, District.district_code)
    rows: Rows = [[f"{first:%Y-%m}", code or "", km or "", en or "", t.new_count, t.renewal_count, t.new_count + t.renewal_count] for t, first, code, km, en in (await db.execute(_months(stmt, start, end))).all()]
    return [*rows, ["", "", "សរុប", "Total", *(sum(r[n] for r in rows) for n in (4, 5, 6))]] if rows else []


async def _monthly(db, me, start, end) -> Rows:
    stmt = visible(RESOURCES["monthly-rows"], me).add_columns(Period.starts_on, Letter.letter_no, Letter.civil_date).join(Period, Period.id == MonthlyRow.period_id).join(Letter, Letter.id == MonthlyRow.letter_id).order_by(Period.starts_on, MonthlyRow.ordinal)
    return [[f"{first:%Y-%m}", r.ordinal, number, str(day), r.kind or ""] for r, first, number, day in (await db.execute(_months(stmt, start, end))).all()]


async def _frozen(db, me, start, end) -> Rows:
    rows = (await db.execute(_span(visible(RESOURCES["report-runs"], me).where(ReportRun.state == "FROZEN").order_by(ReportRun.as_of), ReportRun.as_of, start, end, me))).scalars()
    return [[str(r.id), me.tenant.office_code, r.filter_json.get("month", ""), r.filter_json.get("district") or "", r.filter_json.get("request_kind") or "", _time(r.as_of, me), r.zone_id, (r.result or {}).get("totals", {}).get("total", ""), (r.digest or "")[:16]] for r in rows]


HOLDERS = ["ordinal", "name_kh", "name_en", "gender", "born", "phone", "address", "stall", "notes", "state"]
BY_DISTRICT = ["ordinal", "letter_no", "name_kh", "name_en", "gender", "age", "phone", "address", "stall", "shop", "notes", "state"]


async def _holders(db, me, start, end) -> Rows:
    return [[r[n] for n in HOLDERS] for r in await holders(db, me, start, end)]


async def _holders_by_district(db, me, start, end, district=None) -> Rows:
    return [[r[n] for n in BY_DISTRICT] for r in await holders(db, me, start, end, district)]


REPORTS = {r.code: r for r in [
    Report("RPT-01", "Staff access register", "iam", ["Reference", "Office code", "Office name"], _access),
    Report("RPT-02", "Administrative geography register", "geo", ["Reference", "Authority", "Branch code", "Name (Khmer)", "Name (English)"], _geography),
    Report("RPT-03", "Applicant register", "cus", ["Reference", "Authority", "Family name (Khmer)", "Given name (Khmer)", "Family name (English)", "Given name (English)", "Date of birth", "Gender", "Nationality", "Phone"], _customers),
    Report("RPT-04", "Business premises register", "sit", ["Reference", "Authority", "Applicant", "Trading name"], _companies),
    Report("RPT-05", "Application intake register", "app", ["Reference", "Authority", "Licence year", "Applications from", "Applications until", "State"], _years),
    Report("RPT-06", "Case review register", "rev", ["Reference", "Authority", "Revision", "Reviewer", "Due on", "State"], _assignments),
    Report("RPT-07", "Licence number register", "lic", ["Reference", "Authority", "Licence year", "Prefix", "Last number", "State"], _series),
    Report("RPT-08", "Annual renewal register", "ren", ["Reference", "Authority", "Old letter", "Application", "State"], _renewals),
    Report("RPT-09", "Document production register", "doc", ["Reference", "Authority", "Form type", "Variant", "Language", "Revision", "State"], _templates),
    Report("RPT-10", "Period reconciliation", "rpt", ["Reference", "Authority", "From", "Until (not included)", "State"], _periods, "Months that begin in the chosen time"),
    Report("RPT-11", "District issue totals", "rpt", ["Month", "District code", "Name (Khmer)", "Name (English)", "New", "Renewals", "Total"], _totals, "By the district that was sealed in the letters"),
    Report("RPT-12", "Monthly letter register", "rpt", ["Month", "No.", "Letter no.", "Issued on", "Kind"], _monthly, "Months that were filled in or closed"),
    Report("RPT-13", "Frozen report history", "rpt", ["Reference", "Authority", "Month", "District code", "Request", "As of", "Time zone", "Total", "Digest (SHA-256)"], _frozen, "By the moment of the freeze"),
    Report("RPT-14", "Access migration register", "mig", ["Reference", "Authority", "Digest (SHA-256)", "Copied from Access"], _migration),
    Report("RPT-15", "Oversight and retention register", "aud", ["Reference", "Authority", "Actor", "Event", "Record", "Time"], _oversight, "The newest 20,000 events"),
    Report("RPT-16", "Policy coverage", "jur", ["Office", "Class", "Version", "In force from", "Until (not included)", "Approver", "Gap"], _coverage, "As of the last day of the period"),
    Report("RPT-17", "Certificate language readiness", "loc", ["Form type", "Variant", "Revision", "Language", "Font", "Proof", "Reviewer"], _readiness, "All templates, whatever the period"),
    Report("RPT-18", "Privacy request queue", "gov", ["Case ID", "Request", "Answer until", "State", "Decision", "Link works until"], _privacy, "By the day of the deadline"),
    Report("RPT-19", "Regional recovery evidence", "ops", ["Region", "Restored backup", "Epoch", "Minutes", "Source of the evidence", "State", "Differences"], _recovery),
    # Not in the SRS catalogue: the two lists that the office printed from Access (Appendix K, qrymonthlyreports1 and qrymonthlyreportdistricts)
    Report("RPT-20", "Licence holders", "lic", ["No.", "Name (Khmer)", "Name (English)", "Gender", "Birth year", "Phone", "Address", "Place of business", "Notes", "State"], _holders,
           "Letters issued on these days. Imported ones are listed before they are verified", personal=True, page=holder_page),
    Report("RPT-21", "Licence holders by district", "lic", ["No.", "Letter no.", "Name (Khmer)", "Name (English)", "Gender", "Age", "Phone", "Address", "Stall number", "Trading name", "Notes", "State"], _holders_by_district,
           "The age is counted in the year of issue", personal=True, by_district=True, page=holder_page),
]}

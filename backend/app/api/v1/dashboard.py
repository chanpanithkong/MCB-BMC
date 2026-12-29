"""Start page: what waits for this person. Every card belongs to a right, so nobody sees figures of other modules."""
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.models.auth import Grant, User
from app.models.base import as_utc, utc_now
from app.models.geography import Commune, District, GeoChange, Province, Village
from app.models.jurisdiction import CasePolicy, PolicyVersion
from app.models.languages import NameForm, TemplateReview
from app.models.licensing import Application, Assignment, Customer, Decision, DuplicateCase, Evidence, Finding, Letter, Renewal, SiteChange, Store, Succession
from app.models.migration import MigrationException, Reconciliation
from app.models.operations import IncidentRecord, RecoveryRun
from app.models.oversight import AccessReview, Disposal, Event, Hold
from app.models.printing import Certificate, PrintJob, Reprint
from app.models.privacy import Disclosure, ErasureJob, PrivacyCase
from app.models.reporting import Period as ReportMonth
from app.models.reporting import ReportRun
from app.schemas.common import ok
from app.services.engine import RESOURCES, visible
from app.services.periods import Period, period_report

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _mine(me: CurrentUser, model):
    """Only records of the districts of this person, as in the lists."""
    res = next((r for r in RESOURCES.values() if r.model is model and r.place), None)
    return (visible(res, me) if res else select(model)).with_only_columns(func.count(model.id))


@router.get("/summary")
async def dashboard_summary(period: Period = "30d", me: CurrentUser = Depends(require_permission("dashboard", "view")), db: AsyncSession = Depends(get_db)):
    today, now = me.today(), utc_now()
    cards = [      # right, label, page, table, condition
        ("iam", "Staff waiting for activation", "/users?state=ENROLLED", User, User.state == "ENROLLED"),
        ("iam", "Staff who have not enrolled", "/users?state=PENDING", User, User.state == "PENDING"),
        ("iam", "Grants that wait for a second administrator", "/grants?state=WAITING", Grant, Grant.state == "WAITING"),
        ("iam", "Grants ending within 30 days", "/grants", Grant, (Grant.state == "ACTIVE") & Grant.expires_on.between(today, today + timedelta(days=30))),
        ("geo", "Places not confirmed yet", "/villages?state=DRAFT", Village, Village.state == "DRAFT"),
        ("geo", "Name changes to apply", "/geo-changes?state=DRAFT", GeoChange, GeoChange.state == "DRAFT"),
        ("jur", "Policies to ratify", "/policy-versions?state=DRAFT", PolicyVersion, PolicyVersion.state == "DRAFT"),
        ("jur", "Cases that need a policy review", "/case-policies?state=REVIEW_REQUIRED", CasePolicy, CasePolicy.state == "REVIEW_REQUIRED"),
        ("loc", "Names to verify", "/name-forms?state=DRAFT", NameForm, NameForm.state == "DRAFT"),
        ("loc", "Proofs to sign", "/template-reviews?state=RENDERED", TemplateReview, TemplateReview.state == "RENDERED"),
        ("mig", "Rows held back in the migration", "/exceptions?state=DRAFT", MigrationException, MigrationException.state == "DRAFT"),
        ("mig", "Tables to sign off", "/reconciliations?state=DRAFT", Reconciliation, Reconciliation.state == "DRAFT"),
        ("aud", "Access reviews to complete", "/access-reviews?state=DRAFT", AccessReview, AccessReview.state == "DRAFT"),
        ("aud", "Holds in force", "/holds?state=PLACED", Hold, Hold.state == "PLACED"),
        ("aud", "Removals to confirm", "/disposals?state=SCHEDULED", Disposal, Disposal.state == "SCHEDULED"),
        ("gov", "Privacy cases still open", "/privacy-cases", PrivacyCase, PrivacyCase.state.not_in(["DELIVERED", "CLOSED"])),
        ("gov", "Privacy cases past their deadline", "/privacy-cases", PrivacyCase, PrivacyCase.state.not_in(["DELIVERED", "CLOSED"]) & (PrivacyCase.deadline_at < now)),
        ("gov", "Disclosures to release", "/disclosures?state=DRAFT", Disclosure, Disclosure.state == "DRAFT"),
        ("gov", "Erasures to execute", "/erasure-jobs", ErasureJob, ErasureJob.state.in_(["DRAFT", "PARTIAL"])),
        ("ops", "Open incidents", "/incident-records", IncidentRecord, IncidentRecord.state != "CLOSED"),
        ("ops", "Recoveries not reconciled", "/recovery-runs", RecoveryRun, RecoveryRun.state != "RECONCILED"),
        ("cus", "Applicants to check", "/customers?state=DRAFT", Customer, Customer.state == "DRAFT"),
        ("cus", "Duplicates to decide", "/duplicate-cases?state=DRAFT", DuplicateCase, DuplicateCase.state == "DRAFT"),
        ("sit", "Stores to check", "/stores?state=DRAFT", Store, Store.state == "DRAFT"),
        ("sit", "Relocations to apply", "/site-changes?state=DRAFT", SiteChange, SiteChange.state == "DRAFT"),
        ("app", "Applications in preparation", "/applications?state=DRAFT", Application, Application.state == "DRAFT"),
        ("app", "Applications to correct", "/applications?state=RETURNED", Application, Application.state == "RETURNED"),
        ("app", "Evidence to look at", "/evidence?state=DRAFT", Evidence, Evidence.state == "DRAFT"),
        ("rev", "Cases to claim", "/assignments?state=DRAFT", Assignment, Assignment.state == "DRAFT"),
        ("rev", "My reviews", "/assignments?state=CLAIMED", Assignment, (Assignment.state == "CLAIMED") & (Assignment.user_id == me.id)),
        ("rev", "Open findings", "/findings?state=RAISED", Finding, Finding.state == "RAISED"),
        ("rev", "Cases to decide", "/decisions?state=DRAFT", Decision, Decision.state == "DRAFT"),
        ("lic", "Letters to issue", "/letters?state=PENDING", Letter, Letter.state == "PENDING"),
        ("lic", "Imported letters to verify", "/letters?state=IMPORTED", Letter, Letter.state == "IMPORTED"),
        ("ren", "Renewals to link", "/renewals?state=DRAFT", Renewal, Renewal.state == "DRAFT"),
        ("ren", "New licences that start", "/successions?state=DRAFT", Succession, (Succession.state == "DRAFT") & (Succession.effective_on <= me.today())),
        ("doc", "Certificates to make", "/certificates?state=DRAFT", Certificate, Certificate.state == "DRAFT"),
        ("doc", "Prints to release", "/print-jobs?state=DRAFT", PrintJob, PrintJob.state == "DRAFT"),
        ("doc", "Originals to print", "/print-jobs?state=RELEASED", PrintJob, PrintJob.state == "RELEASED"),
        ("doc", "Reprints to approve", "/reprints?state=DRAFT", Reprint, Reprint.state == "DRAFT"),
        ("rpt", "Months to close", "/periods?state=DRAFT", ReportMonth, (ReportMonth.state == "DRAFT") & (ReportMonth.ends_on <= me.today())),
        ("rpt", "Reports to freeze", "/report-runs?state=DRAFT", ReportRun, ReportRun.state == "DRAFT"),
        # __DASHBOARD_KPIS__
    ]
    kpis = []
    for module, label, href, model, condition in cards:
        # The auditor reads every module; the start page shows what belongs to the own work
        if module == "rev" and model is not Decision and not me.has_permission(module, "M"):
            continue          # the approver decides, but reviews nothing
        if me.has_permission(module, "C") or me.has_permission(module, "M") or me.has_permission(module, "A"):
            kpis.append({"key": label, "label": label, "value": int(await db.scalar(_mine(me, model).where(condition)) or 0), "format": "number", "href": href})
    if me.has_permission("geo", "V"):
        places = [int(await db.scalar(select(func.count(m.id))) or 0) for m in (Province, District, Commune, Village)]
    else:
        places = None
    everything = me.has_permission("aud", "V")
    where = [] if everything else [Event.actor_ref == me.username]
    recent = (await db.execute(select(Event).where(*where).order_by(Event.seq_no.desc()).limit(10))).scalars()
    return ok({
        "kpis": kpis, "places": places, "scope": "authority" if everything else "own",
        "performance": await period_report(db, period=period, timezone_name=str(me.zone), stamp=Event.occurred_at, measures={"actions": func.count(Event.id)}, where=where),
        "recent_activity": [{"action": e.event_type, "actor": e.actor_ref, "entity_id": e.object_ref, "created_at": as_utc(e.occurred_at).isoformat()} for e in recent],
    })

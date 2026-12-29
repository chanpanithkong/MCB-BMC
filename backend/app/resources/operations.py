"""M16 Enterprise operations."""
import re
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import conflict, forbidden, unprocessable
from app.models.auth import Grant, Tenant, User
from app.models.base import as_utc, utc_now
from app.models.licensing import LetterSnapshot, NumberSeries
from app.models.operations import FederatedIdentity, IdentityProvider, IncidentRecord, ProvisioningEvent, RecoveryRun, ServiceSite
from app.models.oversight import Event
from app.models.privacy import ResidencyRule
from app.resources.documents import replay_jobs
from app.resources.oversight import check_chain
from app.resources.privacy import reapply_erasures, region_denied, region_refusal, report_region
from app.services.accounts import suspend
from app.services.common import emit_event
from app.services.engine import Action, Ctx, F, Resource, register
from app.services.writer import LEASE


# ─── Identity providers ────────────────────────────────────────────────────
async def _connect(ctx: Ctx, row: IdentityProvider, p: dict) -> dict:
    from app.services.sso import discover

    found = await discover(row.issuer)
    row.state, row.enabled_at = "CONNECTED", utc_now()
    return {"authorization_endpoint": found["authorization_endpoint"]}


async def _disconnect(ctx: Ctx, row: IdentityProvider, p: dict) -> dict:
    row.state, row.enabled_at = "DRAFT", None
    return {}


async def _link(ctx: Ctx, row: IdentityProvider, p: dict) -> dict:
    """BR-OPS-01: provider and stable subject, never an email address, decide who somebody is."""
    if p["user_id"] == ctx.me.id:
        raise forbidden("Another person links your own account")
    link = (await ctx.db.execute(select(FederatedIdentity).where(FederatedIdentity.identity_provider_id == row.id, FederatedIdentity.subject_ref == p["subject_ref"]))).scalar_one_or_none()
    if link and link.user_id != p["user_id"]:
        raise conflict("SUBJECT_LINKED", "This subject already belongs to another member of staff.", "អត្តសញ្ញាណនេះជារបស់បុគ្គលិកផ្សេងរួចហើយ។")
    if link is None:
        ctx.db.add(FederatedIdentity(identity_provider_id=row.id, subject_ref=p["subject_ref"], user_id=p["user_id"], last_event_seq=0, state="ACTIVE"))
        await ctx.db.flush()
    return {"user_id": str(p["user_id"])}


async def _provider_extra(ctx: Ctx, row: IdentityProvider) -> dict:
    rows = (await ctx.db.execute(select(FederatedIdentity, User.username).join(User, User.id == FederatedIdentity.user_id).where(FederatedIdentity.identity_provider_id == row.id))).all()
    return {"linked": [{"user": name, "subject_ref": link.subject_ref} for link, name in rows]}


register(Resource(
    path="identity-providers", module="ops", model=IdentityProvider, title="Identity providers", ui="UI-OPS-01", api=1, purpose="Map a verified enterprise identity to an authority by provider and stable subject.",
    label=lambda r: r.issuer, search=["issuer", "client_ref"], states=["DRAFT", "CONNECTED"], duplicate="DUPLICATE_PROVIDER",
    fields=[F("issuer", "Issuer", pattern=r"^https://[^\s]+$", max=300, help="Address of the provider, starting with https://"), F("client_ref", "Client ID", help="Registered as a public client with PKCE. No secret is kept here."),
            F("allowed_groups", "Permitted groups", "tags", required=False, listed=False, help="Empty: every linked member of staff"), F("enabled_at", "Connected since", "time", required=False, write=False)],
    extra=_provider_extra,
    actions=[Action("connect", "Connect", _connect, states=["DRAFT"], api="API-OPS-005", help="Reads the settings of the provider and offers it on the sign-in page."),
             Action("link", "Link a member of staff", _link, states=["CONNECTED"], params=[F("subject_ref", "Subject at the provider"), F("user_id", "User", ref="users")]),
             Action("disconnect", "Disconnect", _disconnect, states=["CONNECTED"])]))


# ─── Provisioning events ───────────────────────────────────────────────────
async def _prov_create(ctx: Ctx, data: dict) -> None:
    data["received_at"] = data.get("received_at") or utc_now()


async def _apply_event(ctx: Ctx, row: ProvisioningEvent, p: dict) -> dict:
    """FR-154: events of one subject work only in the order of the source. What comes late changes nothing."""
    if row.user_id == ctx.me.id:
        raise forbidden("Nobody applies a change to their own account")
    link = (await ctx.db.execute(select(FederatedIdentity).where(FederatedIdentity.identity_provider_id == row.identity_provider_id, FederatedIdentity.subject_ref == row.subject_ref).with_for_update())).scalar_one_or_none()
    if link and link.user_id != row.user_id:
        raise conflict("SUBJECT_LINKED", "This subject belongs to another member of staff.", "អត្តសញ្ញាណនេះជារបស់បុគ្គលិកផ្សេង។")
    if link is None:
        link = FederatedIdentity(identity_provider_id=row.identity_provider_id, subject_ref=row.subject_ref, user_id=row.user_id, last_event_seq=0, state="ACTIVE")
        ctx.db.add(link)
    if row.event_seq <= link.last_event_seq:
        row.state = "SUPPRESSED"
        return {"applied": False, "last_event_seq": link.last_event_seq}
    link.last_event_seq = row.event_seq
    user = await ctx.get(User, row.user_id, "user_id")
    outcome: dict[str, Any] = {"applied": True}
    if row.change_kind == "SUSPEND":
        outcome["sessions_ended"] = await suspend(ctx.db, user)
        grants = (await ctx.db.execute(select(Grant).where(Grant.user_id == user.id, Grant.state.in_(["ACTIVE", "WAITING"])))).scalars().all()
        for g in grants:
            g.state, g.expires_on = "EXPIRED", min(g.expires_on, ctx.today() - timedelta(days=1))
        outcome["grants_ended"] = len(grants)
    elif user.state == "SUSPENDED" and user.enrolled_at is not None:
        user.state, user.is_active = "ACTIVE", True      # roles come only from new grants of an administrator
    row.state = "APPLIED"
    return outcome


register(Resource(
    path="provisioning-events", module="ops", model=ProvisioningEvent, title="Provisioning events", ui="UI-OPS-02", api=6, purpose="Disable departed staff and terminate all sessions within the agreed revocation interval.",
    label=lambda r: f"{r.change_kind} {r.event_seq} · {r.subject_ref}", search=["subject_ref", "external_ref", "change_kind"], patch=False, states=["DRAFT", "APPLIED", "SUPPRESSED"], duplicate="DUPLICATE_EVENT", order="-received_at",
    fields=[F("identity_provider_id", "Identity provider", ref="identity-providers"), F("subject_ref", "Subject at the provider"), F("user_id", "User", ref="users"), F("change_kind", "Change", options=["GRANT", "SUSPEND"], max=10),
            F("event_seq", "Number at the source", "int", min=1), F("external_ref", "Event ID at the source", listed=False), F("received_at", "Received", "time", required=False)],
    before_create=_prov_create,
    actions=[Action("apply", "Apply", _apply_event, states=["DRAFT"], api="API-OPS-009", help="A suspension ends sessions, grants and export links at once.")]))


# ─── Service sites ─────────────────────────────────────────────────────────
async def _site_create(ctx: Ctx, data: dict) -> None:
    rule = await ctx.get(ResidencyRule, data["residency_rule_id"], "residency_rule_id")
    if data["region_code"] not in rule.allowed_regions:
        reason = f"{data['region_code']} is not permitted by the residency rule"
        await report_region(ctx.db, reason, ctx.me.username, f"residency_rules:{rule.id}")
        await ctx.fail_after_saving(region_denied(reason))
    primaries = await ctx.db.scalar(select(func.count(ServiceSite.id)).where(ServiceSite.site_role == "PRIMARY"))
    if data["site_role"] == "PRIMARY" and primaries:
        raise conflict("PRIMARY_EXISTS", "There is a primary site already. Register a standby and promote it.", "មានទីតាំងសំខាន់រួចហើយ។ សូមចុះឈ្មោះទីតាំងបម្រុង ហើយដំឡើងវា។")
    data["health_at"], data["state"], data["fence_epoch"] = utc_now(), "ACTIVE", 1 if data["site_role"] == "PRIMARY" else 0
    if data["site_role"] == "PRIMARY":
        data["writer_lease_until"] = utc_now() + LEASE


async def _health(ctx: Ctx, row: ServiceSite, p: dict) -> dict:
    row.health_at = utc_now()
    return {}


async def _request_promotion(ctx: Ctx, row: ServiceSite, p: dict) -> dict:
    if row.site_role == "PRIMARY":
        raise conflict("INVALID_STATE", "This site is the primary one already.", "ទីតាំងនេះជាទីតាំងសំខាន់រួចហើយ។")
    row.promotion_requested_by = ctx.me.id
    return {"reason": p["reason"]}


async def _promote(ctx: Ctx, row: ServiceSite, p: dict) -> dict:
    """FR-155: permitted region, the epoch the operator saw, a second person, and the old writer fenced before the new one starts."""
    await ctx.db.execute(select(Tenant.id).where(Tenant.id == ctx.tenant.id).with_for_update())
    sites = (await ctx.db.execute(select(ServiceSite).with_for_update().execution_options(populate_existing=True))).scalars().all()
    epoch = max(s.fence_epoch for s in sites)
    if p["expected_epoch"] != epoch:
        raise conflict("STALE_EPOCH", f"Another promotion came first. The epoch is {epoch} now.", "មានការដំឡើងមួយទៀតកើតឡើងមុន។", {"epoch": epoch})
    if row.promotion_requested_by is None:
        raise conflict("PROMOTION_NOT_REQUESTED", "Somebody has to request the promotion first.", "ត្រូវមានអ្នកស្នើសុំការដំឡើងជាមុនសិន។")
    if row.promotion_requested_by == ctx.me.id:
        raise forbidden("A second person approves the promotion")
    rule = (await ctx.db.execute(select(ResidencyRule).where(ResidencyRule.id == row.residency_rule_id))).scalar_one()
    reason = f"{row.region_code} is not permitted by an enforced residency rule" if rule.state != "ENFORCED" or row.region_code not in rule.allowed_regions else None
    reason = reason or await region_refusal(ctx.db, "primary", row.region_code, rule.jurisdiction_id)
    if reason:
        await report_region(ctx.db, reason, ctx.me.username, f"service_sites:{row.id}")
        await ctx.fail_after_saving(region_denied(reason))
    old = [s for s in sites if s.site_role == "PRIMARY"]
    for site in old:
        if site.writer_lease_until and as_utc(site.writer_lease_until) > utc_now() and not p.get("old_writer_stopped"):
            raise conflict("WRITER_ACTIVE", f"The present writer {site.region_code} holds its lease until {as_utc(site.writer_lease_until).isoformat()}. Stop it first or wait.",
                           "ទីតាំងសរសេរបច្ចុប្បន្ននៅដំណើរការ។ សូមបញ្ឈប់វាជាមុនសិន ឬរង់ចាំ។", {"region": site.region_code})
        site.site_role, site.writer_lease_until = "FENCED", None
    row.site_role, row.fence_epoch, row.writer_lease_until, row.promotion_requested_by = "PRIMARY", epoch + 1, utc_now() + LEASE, None
    return {"epoch": epoch + 1, "fenced": [s.region_code for s in old]}


async def _site_extra(ctx: Ctx, row: ServiceSite) -> dict:
    epoch = await ctx.db.scalar(select(func.max(ServiceSite.fence_epoch)))
    return {"epoch": epoch, "this_installation": bool(get_settings().SERVICE_REGION) and get_settings().SERVICE_REGION == row.region_code, "promotion_requested": row.promotion_requested_by is not None}


register(Resource(
    path="service-sites", module="ops", model=ServiceSite, title="Service sites", ui="UI-OPS-03", api=10, purpose="Confirm residency eligibility and fence the previous writer before enabling a standby.",
    label=lambda r: f"{r.region_code} · {r.site_role}", search=["region_code", "site_role"], patch=False, states=["ACTIVE"], initial_state="ACTIVE",
    fields=[F("region_code", "Region", max=30), F("site_role", "Role", options=["PRIMARY", "STANDBY"], max=12), F("residency_rule_id", "Residency rule", ref="residency-rules", listed=False),
            F("health_at", "Last sign of life", "time", write=False), F("fence_epoch", "Epoch", "int", write=False), F("writer_lease_until", "May write until", "time", required=False, write=False)],
    before_create=_site_create, extra=_site_extra,
    actions=[Action("report-health", "Report health", _health), Action("request-promotion", "Request promotion", _request_promotion, params=[F("reason", "Reason", "long")]),
             Action("promote-site", "Promote", _promote, letter="A", api="API-OPS-014", help="By a second person. Only one site may write at any time.",
                    params=[F("expected_epoch", "Epoch you see now", "int"), F("old_writer_stopped", "The present writer is stopped for certain", "bool", required=False)])]))


# ─── Recovery runs ─────────────────────────────────────────────────────────
EVIDENCE = re.compile(r"^(series:[0-9a-f-]{36}=\d+|events=\d+|snapshot:[0-9a-f-]{36}=[0-9a-f]{64})$")


async def compare(db: AsyncSession, evidence: list[str]) -> list[dict[str, Any]]:
    """What outside records prove against what the restored database knows (FR-157)."""
    differences: list[dict[str, Any]] = []
    for line in evidence:
        what, _, expected = line.partition("=")
        if what == "events":
            found = await db.scalar(select(func.max(Event.seq_no))) or 0
            if found < int(expected):
                differences.append({"kind": "EVENTS", "reference": "events", "expected": expected, "restored": str(found)})
        elif what.startswith("series:"):
            value = await db.scalar(select(NumberSeries.last_value).where(NumberSeries.id == uuid.UUID(what[7:])))
            if value is None or value < int(expected):
                differences.append({"kind": "SERIES", "reference": what[7:], "expected": expected, "restored": None if value is None else str(value)})
        else:
            sealed = await db.scalar(select(LetterSnapshot.digest).where(LetterSnapshot.id == uuid.UUID(what[9:])))
            if sealed != expected:
                differences.append({"kind": "SNAPSHOT", "reference": what[9:], "expected": expected, "restored": sealed})
    broken = await check_chain(db)
    if broken:
        differences.append({"kind": "EVENT_CHAIN", "reference": "events", "expected": "intact", "restored": f"broken at {broken}"})
    return differences


async def _run_create(ctx: Ctx, data: dict) -> None:
    for line in data["evidence"]:
        if not EVIDENCE.match(line):
            raise unprocessable("ERR_VALIDATION_FAILED", f"{line} is not evidence such as events=120", details=[{"field": "evidence"}])
    data["started_at"] = data.get("started_at") or utc_now()


async def _run_created(ctx: Ctx, row: RecoveryRun) -> None:
    ctx.tenant.read_only = True
    row.differences = await compare(ctx.db, row.evidence)


async def _reconcile(ctx: Ctx, row: RecoveryRun, p: dict) -> dict:
    if row.created_by == ctx.me.id:
        raise forbidden("A second person verifies the recovery")
    differences = await compare(ctx.db, row.evidence)
    accepted = []
    if p.get("accept_series"):       # numbers that were given out before the loss are never given out again
        for d in [d for d in differences if d["kind"] == "SERIES" and d["restored"] is not None]:
            series = (await ctx.db.execute(select(NumberSeries).where(NumberSeries.id == uuid.UUID(d["reference"])).with_for_update())).scalar_one()
            series.last_value = max(series.last_value, int(d["expected"]))
            accepted.append(d)
        await ctx.db.flush()
        differences = [d for d in differences if d not in accepted]
    if p.get("missing_events_basis"):
        accepted += [d for d in differences if d["kind"] == "EVENTS"]
        differences = [d for d in differences if d["kind"] != "EVENTS"]
    row.differences = differences
    if differences:
        row.state = "DIFFERENCES"
        return {"reopened": False, "differences": differences, "accepted": accepted}
    erased = await reapply_erasures(ctx.db, ctx.tenant.id)
    papers = await replay_jobs(ctx)        # FR-158: pending originals, under the records they had
    row.state, row.restored_at = "RECONCILED", utc_now()
    await ctx.db.flush()
    still = await ctx.db.scalar(select(func.count(RecoveryRun.id)).where(RecoveryRun.state != "RECONCILED"))
    ctx.tenant.read_only = bool(still)
    return {"reopened": not still, "differences": [], "accepted": accepted, "erased_again": erased, "print_jobs": papers, "missing_events_basis": p.get("missing_events_basis")}


async def _run_extra(ctx: Ctx, row: RecoveryRun) -> dict:
    return {"differences": row.differences, "read_only": ctx.tenant.read_only}


register(Resource(
    path="recovery-runs", module="ops", model=RecoveryRun, title="Recovery runs", ui="UI-OPS-04", api=15, purpose="Compare restored decisions, sealed payloads and series high-water values before reopening.",
    label=lambda r: r.checkpoint_ref, search=["checkpoint_ref", "evidence_ref"], patch=False, recovery=True, states=["DRAFT", "DIFFERENCES", "RECONCILED"], order="-started_at",
    fields=[F("service_site_id", "Service site", ref="service-sites"), F("started_at", "Started", "time", required=False), F("checkpoint_ref", "Restored backup"), F("evidence_ref", "Source of the evidence", listed=False),
            F("evidence", "Evidence", "tags", listed=False, help="events=120, series:<id>=57 or snapshot:<id>=<digest>"), F("restored_at", "Reopened", "time", required=False, write=False)],
    before_create=_run_create, after_create=_run_created, extra=_run_extra,
    actions=[Action("reconcile", "Reconcile", _reconcile, states=["DRAFT", "DIFFERENCES"], api="API-OPS-018", help="By a second person. The authority opens again only without differences.",
                    params=[F("accept_series", "Skip numbers that were given out before the loss", "bool", required=False), F("missing_events_basis", "Reason why missing events are accepted", "long", required=False)])]))


# ─── Incidents ─────────────────────────────────────────────────────────────
def _entry(who: str, what: str, **more: Any) -> dict[str, Any]:
    return {"at": utc_now().isoformat(), "by": who, "what": what, **more}


async def _owner(ctx: Ctx, name: str) -> User:
    user = (await ctx.db.execute(select(User).where(User.username == name.lower(), User.is_active.is_(True)))).scalar_one_or_none()
    if user is None:
        raise unprocessable("UNKNOWN_REFERENCE", "Nobody with this login name works here", "គ្មានបុគ្គលិកដែលមានឈ្មោះចូលប្រើនេះទេ", [{"field": "owner_ref"}])
    return user


async def _incident_create(ctx: Ctx, data: dict) -> None:
    data["owner_ref"] = (await _owner(ctx, data["owner_ref"])).username
    data["response_log"] = [_entry(ctx.me.username, "RECORDED")]


async def _incident_update(ctx: Ctx, row: IncidentRecord, data: dict) -> None:
    if "owner_ref" in data:
        data["owner_ref"] = (await _owner(ctx, data["owner_ref"])).username
    row.response_log = [*row.response_log, _entry(ctx.me.username, "CHANGED", fields=sorted(data))]


async def alert_incident(db: AsyncSession, row: IncidentRecord, owner: User | None) -> None:
    """FR-159: reference and severity only. The title is typed by people and could name an applicant."""
    from app.api.v1.notifications import notify

    text = f"Incident {str(row.id)[:8]}, severity {row.severity}. Open the incident record for details."
    severity = "CRITICAL" if row.severity in ("HIGH", "CRITICAL") else "WARNING"
    if owner:
        await notify(db, title="You own an incident", message=text, severity=severity, href="/incident-records", user_id=owner.id, category="incident")
    await notify(db, title="Incident escalated", message=text, severity=severity, href="/incident-records", role_code="OPERATIONS_LEAD", category="incident")


async def _escalate(ctx: Ctx, row: IncidentRecord, p: dict) -> dict:
    await alert_incident(ctx.db, row, await _owner(ctx, row.owner_ref))
    row.state = "ESCALATED"
    row.response_log = [*row.response_log, _entry(ctx.me.username, "ESCALATED", note=p.get("note") or "")]
    return {"alerted": row.owner_ref}


async def _note(ctx: Ctx, row: IncidentRecord, p: dict) -> dict:
    row.response_log = [*row.response_log, _entry(ctx.me.username, "NOTE", note=p["note"], evidence_ref=p.get("evidence_ref") or "")]
    return {}


async def _close(ctx: Ctx, row: IncidentRecord, p: dict) -> dict:
    if row.owner_ref == ctx.me.username:
        raise forbidden("Somebody else than the owner reviews and closes an incident")
    if not as_utc(row.detected_at) <= as_utc(p["contained_at"]) <= utc_now():
        raise unprocessable("ERR_VALIDATION_FAILED", "Containment lies between detection and now", "ពេលទប់ស្កាត់ត្រូវនៅចន្លោះការរកឃើញ និងឥឡូវនេះ", [{"field": "contained_at"}])
    row.contained_at, row.rationale, row.evidence_ref, row.state = p["contained_at"], p["rationale"], p["evidence_ref"], "CLOSED"
    row.response_log = [*row.response_log, _entry(ctx.me.username, "CLOSED", notification=p["notification"], evidence_ref=p["evidence_ref"])]
    return {"reviewer": ctx.me.username, "notification": p["notification"]}


async def _incident_extra(ctx: Ctx, row: IncidentRecord) -> dict:
    return {"timeline": row.response_log, "review_overdue": row.state != "CLOSED" and as_utc(row.review_due_at) < utc_now()}


async def open_incident(db: AsyncSession, title: str, severity: str, key: str) -> IncidentRecord | None:
    """For automatic checks. The same finding opens one incident until somebody closes it."""
    same = await db.scalar(select(func.count(IncidentRecord.id)).where(IncidentRecord.title == title, IncidentRecord.state != "CLOSED"))
    if same:
        return None
    row = IncidentRecord(title=title, severity=severity, detected_at=utc_now(), owner_ref="operations", review_due_at=utc_now() + timedelta(days=3), response_log=[_entry("system", "RECORDED", note=key)], state="ESCALATED")
    db.add(row)
    await db.flush()
    await alert_incident(db, row, None)
    await emit_event(db, "incident_records.opened", f"incident_records:{row.id}", "system", {"check": key})
    return row


async def check_data_regions(db: AsyncSession) -> int:
    """SEC-41, daily: where the data really is against where it may be."""
    found = 0
    for dataset, region in get_settings().DATA_REGIONS.items():
        if await db.scalar(select(func.count(ResidencyRule.id)).where(ResidencyRule.state == "ENFORCED", ResidencyRule.dataset_type == dataset)):
            reason = await region_refusal(db, dataset, region)
            if reason and await open_incident(db, f"Data location: {dataset} in {region}", "HIGH", f"region:{dataset}:{region}"):
                await report_region(db, reason, "system", f"dataset:{dataset}")
                found += 1
    return found


register(Resource(
    path="incident-records", module="ops", model=IncidentRecord, title="Incident records", ui="UI-OPS-05", api=19, purpose="Route service or privacy incidents to named responders under the authority response plan.",
    label=lambda r: f"{r.severity} · {r.title}", search=["title", "owner_ref", "severity"], editable=["DRAFT", "ESCALATED"], states=["DRAFT", "ESCALATED", "CLOSED"], order="-detected_at",
    fields=[F("title", "Title", help="Without names or numbers of applicants"), F("severity", "Severity", options=["LOW", "MEDIUM", "HIGH", "CRITICAL"], max=10), F("detected_at", "Detected", "time", edit=False), F("owner_ref", "Owner", max=60, help="Login name of the responder"),
            F("review_due_at", "Review until", "time"), F("contained_at", "Contained", "time", required=False, write=False, listed=False), F("rationale", "Rationale", "long", required=False, write=False, listed=False), F("evidence_ref", "Evidence", required=False, write=False, listed=False)],
    before_create=_incident_create, before_update=_incident_update, extra=_incident_extra,
    actions=[Action("escalate", "Escalate", _escalate, states=["DRAFT", "ESCALATED"], api="API-OPS-023", params=[F("note", "Note", "long", required=False)], help="Alerts the owner and the operations team, without data of applicants."),
             Action("add-note", "Add a note", _note, states=["DRAFT", "ESCALATED"], params=[F("note", "Note", "long"), F("evidence_ref", "Evidence", required=False)]),
             Action("close", "Close", _close, letter="A", states=["ESCALATED"], help="By a reviewer who is not the owner.",
                    params=[F("rationale", "Rationale", "long"), F("contained_at", "Contained", "time"), F("evidence_ref", "Evidence"), F("notification", "Decision on notifying people", options=["NOTIFY", "NOT_REQUIRED", "LEGAL_REVIEW"])])]))

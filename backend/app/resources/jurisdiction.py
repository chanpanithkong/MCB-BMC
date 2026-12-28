"""M13 Jurisdiction policies."""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select

from app.core.exceptions import conflict, forbidden, unprocessable
from app.models.base import as_utc, utc_now
from app.models.jurisdiction import CasePolicy, Jurisdiction, LicenceClass, PolicyVersion, Territory
from app.models.licensing import Application, OperationYear, Store
from app.services.common import emit_event
from app.services.engine import Action, Ctx, F, Resource, register
from app.services.policy import LANGUAGE_TAG, activity_change, overlapping, policy_at, readiness, renewal_window, territory_path


# ─── Offices ───────────────────────────────────────────────────────────────
async def _office_check(ctx: Ctx, data: dict, row=None) -> None:
    import re

    if data.get("time_zone"):
        try:
            ZoneInfo(data["time_zone"])
        except (ZoneInfoNotFoundError, ValueError):
            raise unprocessable("ERR_VALIDATION_FAILED", "Unknown time zone. Use a name such as Asia/Phnom_Penh", "មិនស្គាល់ល្វែងម៉ោង", [{"field": "time_zone"}])
    for tag in data.get("official_languages") or []:
        if not re.match(LANGUAGE_TAG, tag):
            raise unprocessable("ERR_VALIDATION_FAILED", f"{tag} is not a language tag such as km or en", details=[{"field": "official_languages"}])
    days = data.get("weekend_days")
    if days is not None and (any(d not in range(7) for d in days) or len(set(days)) > 6):
        raise unprocessable("ERR_VALIDATION_FAILED", "Weekend days are numbers from 0 (Monday) to 6 (Sunday), at most six", details=[{"field": "weekend_days"}])
    for name in ("official_languages", "weekend_days", "holidays"):
        if name in data and data[name] is None:
            data[name] = []
    for day in data.get("holidays") or []:
        if not re.match(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$", day):
            raise unprocessable("ERR_VALIDATION_FAILED", f"{day} is not a day such as 2027-04-14", details=[{"field": "holidays"}])


async def _office_update(ctx: Ctx, row: Jurisdiction, data: dict) -> None:
    await _office_check(ctx, data)
    if row.state == "ACTIVE" and {"country_code", "time_zone", "office_ref"} & set(data):
        raise conflict("INVALID_STATE", "Country, time zone and office of an active office are fixed.", "ប្រទេស ល្វែងម៉ោង និងការិយាល័យដែលកំពុងដំណើរការមិនអាចផ្លាស់ប្តូរបានទេ។")


async def _activate(ctx: Ctx, row: Jurisdiction, p: dict) -> dict:
    gates = await readiness(ctx.db, row, utc_now())
    still_open = [g for g in gates if g["open"]]
    if still_open:
        raise conflict("GATES_OPEN", "This office cannot open yet: " + "; ".join(g["label"] for g in still_open) + ".", "ការិយាល័យនេះមិនទាន់អាចបើកបានទេ។ សូមពិនិត្យលក្ខខណ្ឌដែលនៅខ្វះ។", {"gates": gates})
    row.state = "ACTIVE"
    return {"authority": ctx.tenant.office_code}


async def _suspend_office(ctx: Ctx, row: Jurisdiction, p: dict) -> dict:
    row.state = "SUSPENDED"
    return {"reason": p["reason"]}


async def _office_extra(ctx: Ctx, row: Jurisdiction) -> dict:
    return {"gates": await readiness(ctx.db, row, utc_now()), "authority": f"{ctx.tenant.office_code} · {ctx.tenant.office_name}"}


register(Resource(
    path="jurisdictions", module="jur", model=Jurisdiction, title="Jurisdictions", ui="UI-JUR-01", api=1, purpose="Bind each office to one jurisdiction, reporting time zone and licensing authority.",
    label=lambda r: f"{r.country_code} · {r.office_ref}", search=["country_code", "office_ref", "time_zone"], editable=["DRAFT", "APPROVED", "ACTIVE", "SUSPENDED"], states=["DRAFT", "ACTIVE", "SUSPENDED"], duplicate="DUPLICATE_OFFICE",
    fields=[F("country_code", "Country code", pattern=r"^[A-Z]{2}$", max=2, help="Two letters, such as KH"), F("office_ref", "Office", max=80), F("time_zone", "Time zone", max=60, default="Asia/Phnom_Penh"),
            F("official_languages", "Official languages", "tags", help="Language tags, such as km, en"), F("weekend_days", "Weekend days", "days", required=False, listed=False, help="0 Monday to 6 Sunday"),
            F("holidays", "Holidays", "tags", required=False, listed=False, help="Days such as 2027-04-14"), F("privacy_response_days", "Privacy answer within (business days)", "int", min=1, default=10, listed=False)],
    before_create=_office_check, before_update=_office_update, extra=_office_extra,
    actions=[Action("activate", "Activate", _activate, states=["DRAFT", "SUSPENDED"], api="API-JUR-005", help="Opens the office when every gate is closed."),
             Action("suspend", "Suspend", _suspend_office, states=["ACTIVE"], params=[F("reason", "Reason", "long")], help="Stops new cases of this office. Decisions made before stay as they are.")]))


# ─── Policy versions ───────────────────────────────────────────────────────
async def _policy_create(ctx: Ctx, data: dict) -> None:
    await _interval(data["effective_at"], data.get("ends_at"))
    last = await ctx.db.scalar(select(func.max(PolicyVersion.version_no)).where(PolicyVersion.jurisdiction_id == data["jurisdiction_id"], PolicyVersion.licence_scope == data["licence_scope"]))
    data["version_no"], data["created_by_user"] = (last or 0) + 1, ctx.me.id


async def _interval(start, end) -> None:
    if end is not None and as_utc(end) <= as_utc(start):
        raise unprocessable("ERR_VALIDATION_FAILED", "The end must be after the start", "ពេលបញ្ចប់ត្រូវតែក្រោយពេលចាប់ផ្តើម", [{"field": "ends_at"}])


async def _policy_update(ctx: Ctx, row: PolicyVersion, data: dict) -> None:
    await _interval(data.get("effective_at") or row.effective_at, data.get("ends_at", row.ends_at))
    row.created_by_user = ctx.me.id      # whoever changes the text is its author for the separation check


async def _ratify(ctx: Ctx, row: PolicyVersion, p: dict) -> dict:
    if ctx.me.id in (row.created_by_user, row.created_by):
        raise forbidden("The author of a policy cannot ratify it")
    # The office row is the lock for all versions of it, so two approvers cannot ratify two overlapping ones
    await ctx.db.execute(select(Jurisdiction.id).where(Jurisdiction.id == row.jurisdiction_id).with_for_update())
    clash = await overlapping(ctx.db, row)
    closed = None
    if p.get("close_previous") and len(clash) == 1 and clash[0].ends_at is None and as_utc(clash[0].effective_at) < as_utc(row.effective_at):
        clash[0].ends_at, closed, clash = row.effective_at, clash[0], []
    if clash:
        raise conflict("POLICY_OVERLAP", f"The period overlaps version {', '.join(str(c.version_no) for c in clash)}.", "រយៈពេលនេះត្រួតស៊ីគ្នាជាមួយកំណែផ្សេង។",
                       {"versions": [{"id": str(c.id), "version_no": c.version_no, "effective_at": as_utc(c.effective_at).isoformat(), "ends_at": as_utc(c.ends_at).isoformat() if c.ends_at else None} for c in clash]})
    if not await ctx.db.scalar(select(func.count(LicenceClass.id)).where(LicenceClass.policy_version_id == row.id, LicenceClass.state == "VALIDATED")):
        raise conflict("NO_VALIDATED_CLASS", "Validate at least one licence class of this version first.", "សូមផ្ទៀងផ្ទាត់ថ្នាក់អាជ្ញាបណ្ណយ៉ាងហោចណាស់មួយជាមុនសិន។")
    row.state, row.approver_id = "RATIFIED", ctx.me.id
    return {"version_no": row.version_no, "effective_at": as_utc(row.effective_at).isoformat(), "closed_version": closed.version_no if closed else None}


async def _classes_of(ctx: Ctx, policy: PolicyVersion | None) -> dict:
    if policy is None:
        return {}
    rows = (await ctx.db.execute(select(LicenceClass).where(LicenceClass.policy_version_id == policy.id))).scalars()
    return {c.class_code: {"activity_codes": c.activity_codes, "document_set": c.document_set, "valid_months": c.valid_months, "renewal_days": c.renewal_days} for c in rows}


async def _policy_extra(ctx: Ctx, row: PolicyVersion) -> dict:
    """Old and new obligations side by side (UI-JUR-02), and the versions that would collide."""
    before = (await ctx.db.execute(select(PolicyVersion).where(PolicyVersion.jurisdiction_id == row.jurisdiction_id, PolicyVersion.licence_scope == row.licence_scope, PolicyVersion.state == "RATIFIED",
                                                               PolicyVersion.effective_at < row.effective_at, PolicyVersion.id != row.id).order_by(PolicyVersion.effective_at.desc()).limit(1))).scalar_one_or_none()
    old, new = await _classes_of(ctx, before), await _classes_of(ctx, row)
    changes = [{"class_code": code, "field": f, "old": old.get(code, {}).get(f), "new": new.get(code, {}).get(f)} for code in sorted({*old, *new})
               for f in ("activity_codes", "document_set", "valid_months", "renewal_days") if old.get(code, {}).get(f) != new.get(code, {}).get(f)]
    return {"previous_version": before.version_no if before else None, "changes": changes, "conflicts": [c.version_no for c in await overlapping(ctx.db, row)] if row.state == "DRAFT" else []}


register(Resource(
    path="policy-versions", module="jur", model=PolicyVersion, title="Policy versions", ui="UI-JUR-02", api=6, purpose="Require independent approval and a nonoverlapping half-open effective interval for each policy version.",
    label=lambda r: f"{r.licence_scope} v{r.version_no}", search=["licence_scope", "evidence_ref"], states=["DRAFT", "RATIFIED"],
    fields=[F("jurisdiction_id", "Office", ref="jurisdictions", edit=False), F("licence_scope", "Licence family", pattern=r"^[A-Z][A-Z0-9_]{1,59}$", max=60, edit=False, default="MONEY_CHANGER", help="Capital letters, such as MONEY_CHANGER"),
            F("version_no", "Version", "int", write=False), F("effective_at", "In force from", "time"), F("ends_at", "Until (not included)", "time", required=False),
            F("transition_rule", "Pending cases", options=["RECHECK", "PRESERVE"], help="RECHECK: review the case again. PRESERVE: finish it under the earlier version."), F("evidence_ref", "Legal review reference", listed=False)],
    before_create=_policy_create, before_update=_policy_update, extra=_policy_extra, order="-effective_at",
    actions=[Action("ratify", "Ratify", _ratify, letter="A", states=["DRAFT"], api="API-JUR-010", help="By an approver who did not write it.",
                    params=[F("close_previous", "End the version before at the start of this one", "bool", required=False)])]))


# ─── Licence classes ───────────────────────────────────────────────────────
async def _class_policy_open(ctx: Ctx, data: dict, row: LicenceClass | None = None) -> None:
    policy = await ctx.get(PolicyVersion, data.get("policy_version_id") or (row and row.policy_version_id), "policy_version_id")
    if policy.state != "DRAFT":
        raise conflict("INVALID_STATE", "A ratified policy is closed. Prepare a new version.", "គោលនយោបាយដែលបានផ្តល់សច្ចាប័នត្រូវបានបិទ។ សូមរៀបចំកំណែថ្មី។")


async def _class_update(ctx: Ctx, row: LicenceClass, data: dict) -> None:
    await _class_policy_open(ctx, data, row)
    row.state = "DRAFT"


async def _class_validate(ctx: Ctx, row: LicenceClass, p: dict) -> dict:
    problems = [text for bad, text in [(not row.activity_codes, "at least one permitted activity"), (not row.document_set, "at least one required document"),
                                       (row.valid_months < 1, "a validity of one month or more"), (row.renewal_days > row.valid_months * 31, "a renewal window shorter than the validity")] if bad]
    if problems:
        raise unprocessable("CLASS_INCOMPLETE", "This class needs " + ", ".join(problems), "ថ្នាក់អាជ្ញាបណ្ណនេះមិនទាន់ពេញលេញ")
    row.state = "VALIDATED"
    return {}


async def _renewal_check(ctx: Ctx, row: LicenceClass, p: dict) -> dict:
    window = renewal_window(row, p["expires_on"], p.get("on") or ctx.today())
    change = activity_change(row, p.get("present_activities") or row.activity_codes, p.get("wanted_activities") or p.get("present_activities") or row.activity_codes)
    return {"window": window, "activities": change, "automatic": window["result"] == "ELIGIBLE" and not change["supervisor_review"]}


register(Resource(
    path="licence-classes", module="jur", model=LicenceClass, title="Licence classes", ui="UI-JUR-03", api=11, purpose="Resolve permitted activities, required evidence and renewal window from the selected licence class.",
    label=lambda r: r.class_code, search=["class_code"], editable=["DRAFT", "VALIDATED"], states=["DRAFT", "VALIDATED"], duplicate="DUPLICATE_CLASS",
    fields=[F("policy_version_id", "Policy version", ref="policy-versions", edit=False), F("class_code", "Class", max=30), F("activity_codes", "Permitted activities", "tags"), F("valid_months", "Valid for (months)", "int", min=1),
            F("renewal_days", "Renewal opens (days before the end)", "int"), F("document_set", "Required documents", "tags")],
    before_create=_class_policy_open, before_update=_class_update,
    actions=[Action("validate", "Validate", _class_validate, states=["DRAFT", "VALIDATED"], api="API-JUR-015", help="Checks that the class is complete."),
             Action("check-renewal", "Check a renewal", _renewal_check, letter="V", help="Shows whether a renewal is early, open or late, and whether the activities changed.",
                    params=[F("expires_on", "Licence ends on", "day"), F("on", "Day of the request", "day", required=False), F("present_activities", "Activities today", "tags", required=False), F("wanted_activities", "Activities requested", "tags", required=False)])]))


# ─── Territories ───────────────────────────────────────────────────────────
async def _place_in_tree(ctx: Ctx, data: dict, row: Territory | None = None) -> None:
    office = data.get("jurisdiction_id") or (row and row.jurisdiction_id)
    parent_id = data["parent_id"] if "parent_id" in data else (row and row.parent_id)
    level = 1
    if parent_id:
        parent = await ctx.get(Territory, parent_id, "parent_id")
        if parent.jurisdiction_id != office:
            raise unprocessable("WRONG_PARENT", "The parent belongs to another jurisdiction", "ដែនដីមេស្ថិតនៅក្នុងយុត្តាធិការផ្សេង", [{"field": "parent_id"}])
        path = await territory_path(ctx.db, parent)
        if row is not None and row.id in {t.id for t in path}:
            raise unprocessable("TERRITORY_CYCLE", "A territory cannot be its own ancestor", "ដែនដីមិនអាចជាមេរបស់ខ្លួនឯងបានទេ", [{"field": "parent_id"}])
        level = len(path) + 1
    data["level_no"] = level
    if data.get("localized_labels") is not None and not any(v.strip() for v in data["localized_labels"].values()):
        raise unprocessable("ERR_VALIDATION_FAILED", "Enter a name in at least one language", details=[{"field": "localized_labels"}])


async def _territory_update(ctx: Ctx, row: Territory, data: dict) -> None:
    if "parent_id" in data and data["parent_id"] != row.parent_id and await ctx.db.scalar(select(func.count(Territory.id)).where(Territory.parent_id == row.id)) and data["parent_id"] != row.id:
        path = await territory_path(ctx.db, await ctx.get(Territory, data["parent_id"], "parent_id")) if data["parent_id"] else []
        if row.id not in {t.id for t in path}:
            raise conflict("INVALID_STATE", "Move the places below this one first.", "សូមផ្លាស់ទីកន្លែងខាងក្រោមជាមុនសិន។")
    await _place_in_tree(ctx, data, row)


def _names(path: list[Territory]) -> list[dict]:
    return [{"code": t.local_code, "level_no": t.level_no, "reporting_level": t.reporting_level, "name_en": t.localized_labels.get("en") or next(iter(t.localized_labels.values()), t.local_code),
             "name_kh": t.localized_labels.get("km", "")} for t in path]


async def _resolve(ctx: Ctx, row: Territory, p: dict) -> dict:
    path = await territory_path(ctx.db, row)
    reporting = [t for t in path if t.reporting_level]
    if len(reporting) != 1:
        raise unprocessable("NO_REPORTING_LEVEL", f"The path needs exactly one reporting level, it has {len(reporting)}", "ផ្លូវនេះត្រូវមានកម្រិតរបាយការណ៍តែមួយ")
    row.state = "RESOLVED"
    return {"path": _names(path), "reporting_ancestor": reporting[0].local_code}


async def _territory_extra(ctx: Ctx, row: Territory) -> dict:
    return {"path": _names(await territory_path(ctx.db, row))}


def _territory_label(r: Territory) -> str:
    return f"{r.local_code} · {r.localized_labels.get('en') or next(iter(r.localized_labels.values()), '')}"


register(Resource(
    path="territories", module="jur", model=Territory, title="Territories", ui="UI-JUR-04", api=16, purpose="Support variable-depth administrative trees with a designated reporting level.",
    label=_territory_label, search=["local_code", "localized_labels"], editable=["DRAFT", "RESOLVED"], states=["DRAFT", "RESOLVED"], duplicate="DUPLICATE_TERRITORY", order="level_no",
    fields=[F("jurisdiction_id", "Office", ref="jurisdictions", edit=False), F("parent_id", "Parent", ref="territories", required=False), F("local_code", "Code", max=30), F("level_no", "Level", "int", write=False),
            F("localized_labels", "Names", "map", help="One name per language tag"), F("reporting_level", "Reports are grouped here", "bool", required=False)],
    before_create=_place_in_tree, before_update=_territory_update, extra=_territory_extra,
    actions=[Action("resolve", "Resolve", _resolve, states=["DRAFT", "RESOLVED"], api="API-JUR-020", help="Follows the path to the top and finds the reporting level.")]))


# ─── Case policies ─────────────────────────────────────────────────────────
async def _case_facts(ctx: Ctx, row: CasePolicy):
    case = await ctx.get(Application, row.application_id, "application_id")
    cls = await ctx.get(LicenceClass, row.licence_class_id, "licence_class_id")
    policy = await ctx.get(PolicyVersion, cls.policy_version_id, "policy_version_id")
    return case, cls, policy


async def _bind(ctx: Ctx, row: CasePolicy, p: dict) -> dict:
    """The policy in force at the moment of submission, not the newest one (FR-124)."""
    case, cls, policy = await _case_facts(ctx, row)
    year = await ctx.get(OperationYear, case.operation_year_id, "operation_year_id")
    if year.jurisdiction_id and year.jurisdiction_id != policy.jurisdiction_id:
        raise unprocessable("WRONG_JURISDICTION", "The case and the licence class belong to different offices", "ករណី និងថ្នាក់អាជ្ញាបណ្ណស្ថិតនៅការិយាល័យផ្សេងគ្នា", [{"field": "licence_class_id"}])
    in_force = await policy_at(ctx.db, policy.jurisdiction_id, policy.licence_scope, as_utc(case.submitted_at) or utc_now())
    if in_force is None:
        raise conflict("NO_POLICY", "No ratified policy was in force when this case was submitted.", "មិនមានគោលនយោបាយចូលជាធរមាននៅពេលដាក់ករណីនេះទេ។")
    if in_force.id != policy.id:
        raise conflict("POLICY_REVIEW_REQUIRED", f"Version {in_force.version_no} was in force. Choose the class of that version.", "សូមជ្រើសរើសថ្នាក់នៃកំណែដែលចូលជាធរមាន។", {"version_no": in_force.version_no})
    row.policy_version_id = row.submitted_policy_ref = in_force.id
    row.state = "BOUND"
    return {"version_no": in_force.version_no, "transition_rule": in_force.transition_rule}


async def recheck_case(ctx: Ctx, row: CasePolicy, stage: str, basis: str | None) -> dict:
    """FR-129, FR-130. M06 calls it before a decision and M07 before a number is reserved."""
    _, cls, policy = await _case_facts(ctx, row)
    submitted = await ctx.get(PolicyVersion, row.submitted_policy_ref, "submitted_policy_ref")
    now_valid = await policy_at(ctx.db, submitted.jurisdiction_id, submitted.licence_scope, utc_now())
    if now_valid is None:
        raise conflict("NO_POLICY", "No ratified policy is in force today. Issuing stops until one is.", "ថ្ងៃនេះមិនមានគោលនយោបាយចូលជាធរមានទេ។")
    if now_valid.id == submitted.id:
        row.review_items = []
        row.state = "CONFIRMED"
        return {"stage": stage, "version_no": submitted.version_no, "changed": False}
    newer = (await ctx.db.execute(select(LicenceClass).where(LicenceClass.policy_version_id == now_valid.id, LicenceClass.class_code == cls.class_code))).scalar_one_or_none()
    added = sorted(set(newer.document_set) - set(cls.document_set)) if newer else ["CLASS_WITHDRAWN"]
    if now_valid.transition_rule == "PRESERVE" and newer is not None:
        if not basis:
            raise unprocessable("BASIS_REQUIRED", "Write down why the earlier policy still applies", "សូមសរសេរមូលហេតុដែលគោលនយោបាយមុននៅតែអនុវត្ត", [{"field": "basis"}])
        setattr(row, "decision_basis" if stage == "DECISION" else "issue_basis", basis)
        row.state, row.review_items = "CONFIRMED", []
        await emit_event(ctx.db, "case_policy.preserved", f"case_policies:{row.id}", ctx.me.username, {
            "stage": stage, "original_version": submitted.version_no, "current_version": now_valid.version_no, "clause": now_valid.transition_rule, "officer": ctx.me.username,
            "ratified_by": str(now_valid.approver_id)})
        return {"stage": stage, "version_no": submitted.version_no, "changed": True, "preserved": True, "clause": now_valid.transition_rule}
    row.state, row.review_items = "REVIEW_REQUIRED", added
    await emit_event(ctx.db, "case_policy.review_required", f"case_policies:{row.id}", ctx.me.username, {"stage": stage, "original_version": submitted.version_no, "current_version": now_valid.version_no, "new_requirements": added})
    await ctx.fail_after_saving(conflict("POLICY_REVIEW_REQUIRED", "The policy changed after this case was submitted. Review the new requirements before going on.",
                                         "គោលនយោបាយបានផ្លាស់ប្តូរក្រោយពេលដាក់ករណីនេះ។ សូមពិនិត្យតម្រូវការថ្មីមុនបន្ត។", {"new_requirements": added, "version_no": now_valid.version_no}))
    return {}


async def _recheck(ctx: Ctx, row: CasePolicy, p: dict) -> dict:
    return await recheck_case(ctx, row, p["stage"], p.get("basis"))


async def _case_extra(ctx: Ctx, row: CasePolicy) -> dict:
    policy = (await ctx.db.execute(select(PolicyVersion).where(PolicyVersion.id == row.submitted_policy_ref))).scalar_one_or_none() if row.submitted_policy_ref else None
    return {"submitted_version": policy.version_no if policy else None, "transition_rule": policy.transition_rule if policy else None}


async def _case_create(ctx: Ctx, data: dict) -> None:
    if await ctx.db.scalar(select(func.count(CasePolicy.id)).where(CasePolicy.application_id == data["application_id"])):
        raise conflict("DUPLICATE_CASE_POLICY", "This case already has a policy record.", "ករណីនេះមានកំណត់ត្រាគោលនយោបាយរួចហើយ។")


register(Resource(
    path="case-policies", module="jur", model=CasePolicy, title="Case policies", ui="UI-JUR-05", api=21, purpose="Recheck policy validity when a pending application reaches decision or issue.",
    label=lambda r: f"#{str(r.id)[:8]}", search=["decision_basis", "issue_basis"], states=["DRAFT", "BOUND", "REVIEW_REQUIRED", "CONFIRMED"], duplicate="DUPLICATE_CASE_POLICY",
    fields=[F("application_id", "Case", ref="applications", edit=False), F("licence_class_id", "Licence class", ref="licence-classes"), F("policy_version_id", "Policy version", ref="policy-versions", required=False, write=False),
            F("review_items", "New requirements", "tags", required=False, write=False), F("decision_basis", "Basis of the decision", "long", required=False, write=False, listed=False), F("issue_basis", "Basis of the issue", "long", required=False, write=False, listed=False)],
    place=lambda villages: CasePolicy.application_id.in_(select(Application.id).where(Application.store_id.in_(select(Store.id).where(Store.village_id.in_(villages))))),
    before_create=_case_create, extra=_case_extra,
    actions=[Action("bind", "Bind", _bind, states=["DRAFT"], api="API-JUR-025", help="Fixes the policy that was in force when the case was submitted."),
             Action("recheck", "Check again", _recheck, letter="A", states=["BOUND", "CONFIRMED", "REVIEW_REQUIRED"], help="Before a decision or an issue: is the policy of the submission still valid?",
                    params=[F("stage", "Stage", options=["DECISION", "ISSUE"]), F("basis", "Basis for keeping the earlier policy", "long", required=False)])]))

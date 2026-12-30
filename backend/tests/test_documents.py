"""M09 Document production (TS-041 to TS-045)."""
import io
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
import pytest_asyncio
from pypdf import PdfReader
from sqlalchemy import func, select, update

from app.core.config import get_settings
from app.models.base import utc_now
from app.models.languages import LocalePack, TemplateReview
from app.models.licensing import LetterSnapshot, Submission, Template
from app.models.oversight import Event
from app.models.printing import Certificate, PrintJob
from app.resources.privacy import erase
from app.services import attachments, layouts
from tests.test_foundation import second_authority
from tests.test_intake import scanner  # noqa: F401
from tests.test_letters import ready  # noqa: F401
from tests.test_operations import sites  # noqa: F401
from tests.test_renewals import issued, renewal  # noqa: F401
from tests.test_review import approved, at_once, submitted

pytestmark = [pytest.mark.asyncio, pytest.mark.usefixtures("sites", "scanner")]


async def published(people, office, db, kind, languages=("km", "en"), variant="A", publish=True):
    """Templates of this form with a signed proof in each language, ready for use."""
    language, registrar, out = await people("language"), await people("registrar"), {}
    for lang in languages:
        found = [t for t in await registrar.get(f"/templates?form_kind={kind}&variant={variant}&page_size=100") if t["locale"] == lang and t["state"] in ("DRAFT", "PUBLISHED")]
        row = next((t for t in found if t["state"] == "PUBLISHED"), None) or (found[0] if found else await registrar.create("templates", form_kind=kind, variant=variant, locale=lang))
        packs = (await db.execute(select(LocalePack).where(LocalePack.jurisdiction_id == uuid.UUID(office["id"]), LocalePack.language_tag == lang, LocalePack.state == "PUBLISHED"))).scalars().all()
        pack = str(packs[0].id) if packs else (await language.act("locale-packs", await language.create("locale-packs", jurisdiction_id=office["id"], language_tag=lang, direction="ltr"), "publish"))["id"]
        if not (await registrar.get(f"/templates/{row['id']}"))["extra"]["signed_proof"]:
            review = await language.create("template-reviews", template_id=row["id"], locale_pack_id=pack, longest_name="កែវ វិជ្ជា Keo Vichea Sovannara", longest_address="តូបលេខ ០០៧ ផ្លូវលេខ ២៧១ Stall 007, Street 271, Phnom Penh")
            assert (await language.act("template-reviews", review, "render"))["state"] == "RENDERED"
            await registrar.act("template-reviews", review, "sign-proof")
        out[lang] = row
    if publish:
        for lang, row in out.items():
            out[lang] = await registrar.act("templates", row, "publish") if row["state"] == "DRAFT" else row
    return out


async def opened(who, path, row, status=200):
    link = await who.post(f"/{path}/{row['id']}/link", status=status)
    return (await who.get(f"/documents/file?grant={link['grant']}")).content if status == 200 else link


def pages(data):
    return [p.extract_text() for p in PdfReader(io.BytesIO(data)).pages]


@pytest_asyncio.fixture
async def letter(people, ready):  # noqa: F811
    waiting, case = await ready[2]()
    return waiting, case


async def rendered(people, office, db, letter, lang="en"):
    registrar, forms = await people("registrar"), await published(people, office, db, "LICENCE_LETTER")
    row = await registrar.create("certificates", letter_id=letter["id"], template_id=forms[lang]["id"])
    return await registrar.act("certificates", row, "render")


async def test_ac081_the_kind_of_request_selects_the_layout(people, office, issued, own_db):  # noqa: F811
    registrar, intake = await people("registrar"), await people("intake")
    new, old = await published(people, office, own_db, "NEW_REQUEST"), await published(people, office, own_db, "RENEWAL_REQUEST")
    case, first, *_ = issued
    request, row = await renewal(people, issued)
    for part, action in (("eligibility", "check"), ("year-links", "validate"), ("renewal-diffs", "acknowledge")):
        for item in await intake.get(f"/{part}?renewal_id={row['id']}"):
            await intake.act(part, item, action)
    await intake.act("applications", request, "submit")

    async def revision(application):
        return (await intake.get(f"/submissions?application_id={application['id']}"))[0]["id"]

    job = await registrar.create("print-jobs", submission_id=await revision(request))
    assert job["template_id"] in {t["id"] for t in old.values()} and job["template_id_label"].startswith("RENEWAL_REQUEST")
    english = await registrar.create("print-jobs", submission_id=await revision(request), template_id=old["en"]["id"])
    await registrar.act("print-jobs", english, "release")
    assert first["letter_no"] in pages(await opened(registrar, "print-jobs", english))[0]
    # A first request has no earlier number, and never the layout of a renewal
    assert (await registrar.create("print-jobs", 422, submission_id=await revision(case), template_id=old["en"]["id"]))["code"] == "WRONG_FORM"
    fresh = await registrar.create("print-jobs", submission_id=await revision(case), template_id=new["en"]["id"])
    await registrar.act("print-jobs", fresh, "release")
    text = pages(await opened(registrar, "print-jobs", fresh))[0]
    assert "Request for a new" in text and "Verified letter" not in text


async def test_ac083_only_sealed_letters_and_approved_templates_become_paper(people, office, letter, own_db):
    registrar, approver = await people("registrar"), await people("approver")
    waiting, _ = letter
    forms = await published(people, office, own_db, "LICENCE_LETTER")
    renewals = await registrar.create("templates", form_kind="RENEWAL_LETTER", variant="A", locale="fr")
    row = await registrar.create("certificates", letter_id=waiting["id"], template_id=forms["en"]["id"])
    assert (await registrar.act("certificates", row, "render", 409))["code"] == "LETTER_NOT_ISSUED"
    assert (await opened(registrar, "certificates", row, 409))["code"] == "NO_FILE"
    assert (await registrar.create("certificates", 422, letter_id=waiting["id"], template_id=renewals["id"]))["code"] == "WRONG_FORM"
    done = await approver.act("letters", waiting, "issue")
    draft = await registrar.create("templates", form_kind="LICENCE_LETTER", variant="A", locale="en")
    assert draft["revision_no"] > forms["en"]["revision_no"]
    other = await registrar.create("certificates", letter_id=waiting["id"], template_id=draft["id"])
    assert (await registrar.act("certificates", other, "render", 409))["code"] == "TEMPLATE_NOT_PUBLISHED"
    assert (await registrar.act("templates", draft, "publish", 409))["code"] == "PROOF_MISSING"
    made = await registrar.act("certificates", row, "render")
    again = await registrar.act("certificates", row, "render")
    assert made["state"] == "RENDERED" and again["outcome"] == {"digest": made["digest"], "made_before": True}       # NFR-30
    assert made["snapshot_digest"] == done["outcome"]["digest"] and made["font_digest"]
    assert (await registrar.create("certificates", 409, letter_id=waiting["id"], template_id=forms["en"]["id"]))["code"] == "DUPLICATE_CERTIFICATE"
    preview = pages(await opened(registrar, "certificates", row))[0]
    assert done["letter_no"] in preview and "PREVIEW" in preview and "LICENCE_LETTER A en" in preview and made["font_digest"][:12] in preview
    # The contents changed behind our back: nothing is printed
    snapshot = (await own_db.execute(select(LetterSnapshot).where(LetterSnapshot.letter_id == uuid.UUID(waiting["id"])))).scalar_one()
    snapshot.payload_json = {**snapshot.payload_json, "letter_no": "1"}
    await own_db.commit()
    khmer = await registrar.create("certificates", letter_id=waiting["id"], template_id=forms["km"]["id"])
    assert (await registrar.act("certificates", khmer, "render", 409))["code"] == "DIGEST_DIFFERS"
    for who in ("intake", "analyst", "auditor", "language"):
        await (await people(who)).get("/certificates", 403)


async def test_a_missing_language_blocks_the_variant_and_a_new_font_needs_new_proofs(people, office, own_db, monkeypatch):
    registrar = await people("registrar")
    forms = await published(people, office, own_db, "LICENCE_LETTER", languages=("en",), variant="B", publish=False)
    error = await registrar.act("templates", forms["en"], "publish", 409)
    assert error["code"] == "PROOF_MISSING" and error["details"]["missing"] == [{"form_kind": "LICENCE_LETTER", "variant": "B", "language": "km"}]
    both = await published(people, office, own_db, "LICENCE_LETTER", variant="B")
    assert both["en"]["state"] == both["km"]["state"] == "PUBLISHED"
    successor = await registrar.create("templates", form_kind="LICENCE_LETTER", variant="B", locale="en", paper_format="LETTER")
    proof = (await own_db.execute(select(TemplateReview).where(TemplateReview.template_id == uuid.UUID(both["en"]["id"]), TemplateReview.state == "SIGNED"))).scalars().first()
    assert (await registrar.get(f"/templates/{both['en']['id']}"))["extra"]["signed_proof"]
    monkeypatch.setitem(layouts.FORMS, "LICENCE_LETTER", "Another title")      # a changed layout, as in a new version of the program
    monkeypatch.setitem(layouts.KHMER, "Another title", "ចំណងជើង")
    assert (await registrar.get(f"/templates/{both['en']['id']}"))["extra"]["signed_proof"] is None and proof.state == "SIGNED"
    monkeypatch.undo()
    assert (await registrar.patch("templates", successor, paper_format="A4"))["paper_format"] == "A4"
    gone = await registrar.act("templates", both["km"], "retire", reason="Letterhead is used up")
    assert gone["state"] == "RETIRED"


async def test_ac085_ac137_ac138_acknowledgements_and_payments_are_different(people, office, own_db, monkeypatch):
    registrar = await people("registrar")
    await published(people, office, own_db, "ACKNOWLEDGEMENT")
    paid_forms = await published(people, office, own_db, "PAYMENT_RECEIPT")
    case = await submitted(people, office)
    error = await registrar.create("receipts", 422, application_id=case["id"], receipt_kind="ACKNOWLEDGEMENT", original_amount="10", currency="USD")
    assert error["code"] == "AMOUNT_NOT_ALLOWED"
    row = await registrar.create("receipts", application_id=case["id"], receipt_kind="ACKNOWLEDGEMENT")
    assert row["amount"] is None and row["currency"] is None and row["receipt_no"] == ""
    assert (await registrar.create("receipts", 409, application_id=case["id"]))["code"] == "DUPLICATE_RECEIPT"
    job = await registrar.create("print-jobs", receipt_id=row["id"])
    assert (await registrar.act("print-jobs", job, "release", 409))["code"] == "NOT_RECORDED"
    done = await registrar.act("receipts", row, "record")
    assert done["receipt_no"].startswith("RC-") and (await registrar.act("receipts", row, "record"))["outcome"]["receipt_no"] == done["receipt_no"]
    await registrar.act("print-jobs", job, "release")
    assert done["receipt_no"] in pages(await opened(registrar, "print-jobs", job))[0]
    # Collection is off until finance approves it
    error = await registrar.create("receipts", 409, application_id=case["id"], receipt_kind="PAYMENT", original_amount="10.1250", currency="USD")
    assert error["code"] == "COLLECTION_DISABLED"
    monkeypatch.setattr(get_settings(), "COLLECTIONS_ENABLED", True)
    assert (await registrar.create("receipts", 422, application_id=case["id"], receipt_kind="PAYMENT"))["code"] == "AMOUNT_MISSING"
    assert (await registrar.create("receipts", 422, application_id=case["id"], receipt_kind="PAYMENT", original_amount="0", currency="USD"))["code"] == "ERR_VALIDATION_FAILED"
    before = (await registrar.get("/receipts/totals"))["totals"]
    dollars = await registrar.create("receipts", application_id=case["id"], receipt_kind="PAYMENT", original_amount="10.1250", currency="USD")
    assert (dollars["original_amount"], dollars["amount"], dollars["currency"]) == ("10.125", "10.13", "USD") and dollars["currency_rule_id"]
    riel = await registrar.create("receipts", application_id=case["id"], receipt_kind="PAYMENT", original_amount="1", currency="USD")
    riel = await registrar.patch("receipts", riel, original_amount="40000", currency="KHR")
    assert riel["amount"] == "40000"
    first, second = [(await registrar.act("receipts", r, "record"))["receipt_no"] for r in (dollars, riel)]
    assert int(second[-5:]) == int(first[-5:]) + 1
    totals = (await registrar.get("/receipts/totals"))["totals"]
    assert float(totals["USD"]) - float(before.get("USD", 0)) == pytest.approx(10.13) and float(totals["KHR"]) - float(before.get("KHR", 0)) == 40000
    paper = await registrar.create("print-jobs", receipt_id=dollars["id"], template_id=paid_forms["en"]["id"])
    await registrar.act("print-jobs", paper, "release")
    assert "10.13 USD" in pages(await opened(registrar, "print-jobs", paper))[0]
    assert (await registrar.patch("receipts", await registrar.get(f"/receipts/{riel['id']}"), 409, currency="USD"))["code"] == "INVALID_STATE"


async def test_ac087_ac089_ac158_one_original_and_marked_copies(people, office, letter, own_db, monkeypatch):
    registrar, approver, operations = await people("registrar"), await people("approver"), await people("operations")
    waiting, _ = letter
    number = (await approver.act("letters", waiting, "issue"))["letter_no"]
    certificate = await rendered(people, office, own_db, waiting)
    assert (await registrar.create("print-jobs", 422, copies=2))["code"] == "ONE_DOCUMENT"
    job = await registrar.create("print-jobs", certificate_id=certificate["id"], copies=2)
    assert (await registrar.create("reprints", 409, print_job_id=job["id"], reason="Lost"))["code"] == "ORIGINAL_NOT_PRINTED"
    assert (await opened(registrar, "print-jobs", job, 409))["code"] == "NO_FILE"
    done = await registrar.act("print-jobs", job, "release")
    again = await registrar.act("print-jobs", job, "release")
    assert done["outcome"] == {"document": number, "copies": 2, "digest": certificate["digest"]} and again["outcome"]["released_before"]
    paper = pages(await opened(registrar, "print-jobs", job))
    assert len(paper) == 2 and number in paper[0] and "COPY" not in paper[0]
    after = await registrar.get(f"/print-jobs/{job['id']}")
    assert after["state"] == "PRINTED" and after["copies"] == 2 and after["printed_at"]
    event = (await own_db.execute(select(Event).where(Event.event_type == "print_jobs.opened", Event.object_ref == f"print_jobs:{job['id']}"))).scalars().first()
    assert event.actor_ref == "registrar" and event.details["copies"] == 2
    # A second revision of the template makes no second original of this letter
    twin = Certificate(letter_id=uuid.UUID(waiting["id"]), template_id=(await own_db.scalar(select(Template.id).where(Template.form_kind == "LICENCE_LETTER", Template.locale == "en", Template.id != uuid.UUID(certificate["template_id"])).limit(1))) or uuid.UUID(certificate["template_id"]))
    if twin.template_id != uuid.UUID(certificate["template_id"]):
        twin.object_key, twin.storage, twin.digest, twin.state = (await own_db.execute(select(Certificate.object_key, Certificate.storage, Certificate.digest, Certificate.state).where(Certificate.id == uuid.UUID(certificate["id"])))).one()
        own_db.add(twin)
        await own_db.execute(update(Template).where(Template.id == twin.template_id).values(state="PUBLISHED"))
        await own_db.commit()
        second = await registrar.create("print-jobs", certificate_id=str(twin.id))
        assert (await registrar.act("print-jobs", second, "release", 409))["code"] == "ORIGINAL_EXISTS"
        await own_db.execute(update(Template).where(Template.id == twin.template_id).values(state="RETIRED"))
        await own_db.commit()
    # A paper jam is no reprint; an hour later it is
    await opened(registrar, "print-jobs", job)
    from app.api.v1 import papers

    monkeypatch.setattr(papers, "utc_now", lambda: utc_now() + timedelta(hours=1))
    assert (await opened(registrar, "print-jobs", job, 409))["code"] == "ORIGINAL_PRINTED"
    monkeypatch.undo()
    assert (await registrar.create("reprints", 422, print_job_id=job["id"]))["code"] == "ERR_VALIDATION_FAILED"
    copy = await registrar.create("reprints", print_job_id=job["id"], reason="The holder lost the letter")
    made = await registrar.act("reprints", copy, "approve")
    assert made["copy_no"] == 1 and made["requested_by"] == "registrar" and made["outcome"]["original"] == job["id"]
    text = pages(await opened(registrar, "reprints", copy))[0]
    assert "COPY 1" in text and number in text and certificate["digest"][:12] in text
    second = await registrar.act("reprints", await registrar.create("reprints", print_job_id=job["id"], reason="Damaged by water"), "approve")
    assert second["copy_no"] == 2
    history = (await approver.get(f"/letters/{waiting['id']}"))["extra"]["certificates"]      # NFR-38
    assert history[0]["marked_copies"] == 2 and history[0]["copies"] == 2 and history[0]["printed_at"]
    # The file is lost in a disaster: the recovery makes the same original again, once
    stored = (await own_db.execute(select(PrintJob).where(PrintJob.id == uuid.UUID(job["id"])))).scalar_one()
    path = Path(get_settings().UPLOAD_DIR) / stored.object_key
    path.unlink()
    assert (await registrar.act("reprints", await registrar.create("reprints", print_job_id=job["id"], reason="Lost again"), "approve", 409))["code"] == "FILE_CHANGED"
    site = (await operations.get("/service-sites?page_size=1"))[0]
    for wanted in (1, 0):
        run = await operations.create("recovery-runs", service_site_id=site["id"], checkpoint_ref="Backup", evidence_ref="Paper", evidence=["events=0"])
        papers_again = (await (await people("operations2")).act("recovery-runs", run, "reconcile"))["outcome"]["print_jobs"]
        assert papers_again["replayed"] == wanted and job["id"] not in papers_again["problems"]
    assert attachments.digest(path.read_bytes()) == certificate["digest"]


async def test_two_people_release_one_job_at_the_same_time(people, office, letter, own_db):
    registrar = await people("registrar")
    waiting, _ = letter
    await (await people("approver")).act("letters", waiting, "issue")
    certificate = await rendered(people, office, own_db, waiting)
    job = await registrar.create("print-jobs", certificate_id=certificate["id"])
    call = (registrar, f"/print-jobs/{job['id']}/release", job, {})
    answers = await at_once(call, call)
    assert [status for status, _ in answers] == [200, 200] and {body["data"]["digest"] for _, body in answers} == {certificate["digest"]}


async def test_a_voided_letter_gets_no_original_and_its_copy_says_so(people, office, letter, own_db):
    registrar, approver = await people("registrar"), await people("approver")
    waiting, _ = letter
    await approver.act("letters", waiting, "issue")
    english, khmer = await rendered(people, office, own_db, waiting), await rendered(people, office, own_db, waiting, "km")
    job = await registrar.create("print-jobs", certificate_id=english["id"])
    await registrar.act("print-jobs", job, "release")
    await opened(registrar, "print-jobs", job)
    unopened = await registrar.create("print-jobs", certificate_id=khmer["id"])
    await registrar.act("print-jobs", unopened, "release")
    await approver.act("voids", await approver.create("voids", letter_id=waiting["id"], reason="Mistake", authorized_by="Order 1"), "confirm")
    for job_before_the_void in (unopened, job):
        assert (await opened(registrar, "print-jobs", job_before_the_void, 409))["code"] == "LETTER_NOT_ISSUED"
    assert (await registrar.get(f"/print-jobs/{unopened['id']}"))["state"] == "RELEASED"
    await own_db.execute(update(PrintJob).where(PrintJob.id == uuid.UUID(unopened["id"])).values(state="DRAFT"))       # as if nobody had released it
    await own_db.commit()
    assert (await registrar.act("print-jobs", unopened, "release", 409))["code"] == "LETTER_NOT_ISSUED"
    copy = await registrar.create("reprints", print_job_id=job["id"], reason="For the file of the court")
    await registrar.act("reprints", copy, "approve")
    assert "VOIDED" in pages(await opened(registrar, "reprints", copy))[0]


async def test_papers_go_with_the_contents_they_show(people, office, letter, own_db):
    registrar = await people("registrar")
    waiting, case = letter
    await (await people("approver")).act("letters", waiting, "issue")
    certificate = await rendered(people, office, own_db, waiting)
    job = await registrar.create("print-jobs", certificate_id=certificate["id"])
    await registrar.act("print-jobs", job, "release")
    forms = await published(people, office, own_db, "NEW_REQUEST")
    revision = await own_db.scalar(select(Submission.id).where(Submission.application_id == uuid.UUID(case["id"])))
    request = await registrar.create("print-jobs", submission_id=str(revision), template_id=forms["en"]["id"])
    await registrar.act("print-jobs", request, "release")
    files = [Path(get_settings().UPLOAD_DIR) / k for k in (await own_db.execute(select(PrintJob.object_key).where(PrintJob.id.in_([uuid.UUID(job["id"]), uuid.UUID(request["id"])])))).scalars()]
    assert len(files) == 2 and all(f.exists() for f in files)
    snapshot = await own_db.scalar(select(LetterSnapshot.id).where(LetterSnapshot.letter_id == uuid.UUID(waiting["id"])))
    await erase(own_db, f"letter_snapshots:{snapshot}")
    await erase(own_db, f"customers:{case['customer_id']}")
    await own_db.commit()
    assert not any(f.exists() for f in files)
    for path, row in (("certificates", certificate), ("print-jobs", job), ("print-jobs", request)):
        left = await registrar.get(f"/{path}/{row['id']}")
        assert left["state"] == "ERASED" and (await opened(registrar, path, row, 409))["code"] == "NO_FILE"
    assert (await registrar.get(f"/certificates/{certificate['id']}"))["digest"] == certificate["digest"]


async def test_links_open_only_what_they_were_made_for(people, office, letter, own_db):
    registrar, intake = await people("registrar"), await people("intake")
    waiting, _ = letter
    await (await people("approver")).act("letters", waiting, "issue")
    certificate = await rendered(people, office, own_db, waiting)
    grant = (await registrar.post(f"/certificates/{certificate['id']}/link"))["grant"]
    assert (await registrar.get(f"/evidence/file?grant={grant}", 410))["code"] == "LINK_EXPIRED"
    assert (await registrar.get("/documents/file?grant=" + "x" * 60, 410))["code"] == "LINK_EXPIRED"
    await intake.post(f"/certificates/{certificate['id']}/link", status=403)
    me = (await registrar.get("/auth/me"))
    stolen = attachments.make_link(uuid.UUID(certificate["id"]), uuid.UUID(me["tenant"]["id"]) if "tenant" in me else (await own_db.scalar(select(Certificate.tenant_id).limit(1))), uuid.UUID((await intake.get("/auth/me"))["id"]), "certificates")
    await registrar.get(f"/documents/file?grant={stolen}", 403)
    _, other = await second_authority(people)
    role = next(r for r in await other.get("/roles?page_size=100") if r["code"] == "ADMINISTRATOR")
    await other.patch("roles", role, rights={"iam": "VCUM", "doc": "VCUMA", "rpt": "VCUMA"})
    await other.post(f"/certificates/{certificate['id']}/link", status=404)
    assert await own_db.scalar(select(func.count(Certificate.id))) and not await other.get("/certificates")


async def test_layout_c_prints_the_pages_of_the_old_database(people, office, letter, own_db):
    """Appendix K: licence in two languages, formal requests and receipts, next to the layouts A and B whose proofs stay valid."""
    registrar, approver, intake = await people("registrar"), await people("approver"), await people("intake")
    waiting, case = letter
    before = await published(people, office, own_db, "LICENCE_LETTER")
    forms = {k: await published(people, office, own_db, k, variant="C") for k in ("LICENCE_LETTER", "NEW_REQUEST", "ACKNOWLEDGEMENT")}
    assert (await registrar.get(f"/templates/{before['en']['id']}"))["extra"]["signed_proof"]
    done = await approver.act("letters", waiting, "issue")
    row = await registrar.act("certificates", await registrar.create("certificates", letter_id=waiting["id"], template_id=forms["LICENCE_LETTER"]["en"]["id"]), "render")
    text = pages(await opened(registrar, "certificates", row))[0]
    for words in ("MONEY CHANGER", "is hereby licensed", "valid until 31 December", "must be displayed", "DIRECTOR", done["letter_no"]):
        assert words in text
    revision = (await intake.get(f"/submissions?application_id={case['id']}"))[0]["id"]
    job = await registrar.create("print-jobs", submission_id=revision, template_id=forms["NEW_REQUEST"]["en"]["id"])
    await registrar.act("print-jobs", job, "release")
    assert "Prakas No." in pages(await opened(registrar, "print-jobs", job))[0]
    receipt = await registrar.act("receipts", await registrar.create("receipts", application_id=case["id"]), "record")
    job = await registrar.create("print-jobs", receipt_id=receipt["id"], template_id=forms["ACKNOWLEDGEMENT"]["en"]["id"])
    await registrar.act("print-jobs", job, "release")
    text = pages(await opened(registrar, "print-jobs", job))[0]
    assert text.count(receipt["receipt_no"]) >= 2 and text.count("no proof of payment") == 2


@pytest.mark.parametrize("lang", ["km", "en"])
async def test_every_page_of_layout_c_fits_and_reports_what_does_not(lang):
    for kind in layouts.FORMS:
        for paper in ("A4", "LETTER"):
            args = dict(office="Office", office_kh="ការិយាល័យ", heading=True, paper=paper, reference="x", created=utc_now())
            good = layouts.sample(kind, "Keo Vichea កែវ វិជ្ជា", "Stall 007, Street 271, Phnom Penh ផ្លូវ ២៧១ រាជធានីភ្នំពេញ")
            data, findings = layouts.draw(kind, "C", layouts.Words(lang), good, **args)
            assert findings == [] and len(pages(data)) == 1, (kind, paper)
            assert layouts.draw(kind, "C", layouts.Words(lang), layouts.sample(kind, "Name " * 60, "Long street " * 60), **args)[1], kind
            assert layouts.draw(kind, "C", layouts.Words("fr"), good, **args)[1]


async def test_amounts_in_khmer_words():
    from app.services.office_layouts import in_khmer_words

    assert {n: in_khmer_words(n) for n in (0, 11, 35000, 100000, 1250500)} == {0: "សូន្យ", 11: "ដប់មួយ", 35000: "សាមសិបប្រាំពាន់", 100000: "មួយរយពាន់", 1250500: "មួយលានពីររយហាសិបពាន់ប្រាំរយ"}

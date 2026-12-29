"""Finished PDFs of M09: where they lie, the marks for copies, and their removal together with the contents they show."""
import io
import uuid
from typing import Any

from pypdf import PdfReader, PdfWriter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, conflict
from app.models.licensing import Submission
from app.models.printing import Certificate, PrintJob, Receipt, Reprint
from app.services.attachments import digest
from app.services.storage_service import delete_object, load_object, store_object

COPY, PREVIEW = "COPY · ច្បាប់ចម្លង", "PREVIEW · មើលជាមុន"


async def keep(row: Any, tenant_id: uuid.UUID, data: bytes, kind: str = "pdf", content_type: str = "application/pdf") -> None:
    """The key comes from the record, so a retry replaces its own file and never leaves a second one (NFR-30)."""
    row.object_key, row.digest = f"{row.__tablename__}/{tenant_id}/{row.id}.{kind}", digest(data)
    row.storage = await store_object(row.object_key, data, content_type)


async def stored(row: Any) -> bytes:
    data = await load_object(row.object_key, row.storage) if row.object_key else None
    if data is None or digest(data) != row.digest:
        raise AppException(409, "FILE_CHANGED", "The stored file is missing or is not the one that was made. Tell operations.", "ឯកសារដែលបានរក្សាទុកបាត់ ឬខុសពីឯកសារដើម។ សូមប្រាប់ផ្នែកប្រតិបត្តិការ។")
    return data


async def discard(row: Any) -> None:
    if row.object_key and not await delete_object(row.object_key, row.storage):
        raise conflict("FILE_STORE_UNAVAILABLE", "The file store does not answer, so nothing was removed. Try again.", "កន្លែងរក្សាទុកឯកសារមិនឆ្លើយតប។ គ្មានអ្វីត្រូវបានលុបទេ។ សូមព្យាយាមម្តងទៀត។")
    row.object_key = ""


async def remove_documents(db: AsyncSession, letters: Any = None, cases: Any = None) -> int:
    """Papers show personal data. They go when the sealed letter or the application they were made from is emptied; digests and dates stay."""
    found: list[Any] = []
    if letters is not None:
        certificates = (await db.execute(select(Certificate).where(Certificate.letter_id.in_(letters)))).scalars().all()
        jobs = (await db.execute(select(PrintJob).where(PrintJob.certificate_id.in_([c.id for c in certificates])))).scalars().all()
        found += [*certificates, *jobs]
    if cases is not None:
        found += (await db.execute(select(PrintJob).where(PrintJob.submission_id.in_(select(Submission.id).where(Submission.application_id.in_(cases))) | PrintJob.receipt_id.in_(select(Receipt.id).where(Receipt.application_id.in_(cases)))))).scalars().all()
    copies = (await db.execute(select(Reprint).where(Reprint.print_job_id.in_([j.id for j in found if isinstance(j, PrintJob)])))).scalars().all()
    for row in [*copies, *found]:
        await discard(row)
        row.state = "ERASED"
    for row in copies:
        row.reason = "•••"
    return len(found) + len(copies)


def repeated(data: bytes, times: int) -> bytes:
    """All copies of one job in one file, so that they leave the printer together."""
    if times < 2:
        return data
    source, writer, out = PdfReader(io.BytesIO(data)), PdfWriter(), io.BytesIO()
    for _ in range(times):
        writer.append(source)
    writer.write(out)
    return out.getvalue()



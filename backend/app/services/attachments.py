"""Files that people hand in (SEC-17): only known kinds, recognised by their first bytes; pictures are drawn again, which
drops hidden data such as the place where a photo was taken; every file passes the malware scanner before anybody can use it."""
import asyncio
import hashlib
import io
import json
import logging
import struct
import uuid
from typing import Any, Optional

from cryptography.fernet import InvalidToken
from PIL import Image, ImageOps

from app.core.config import get_settings
from app.core.exceptions import AppException, unprocessable
from app.core.security import data_cipher

logger = logging.getLogger("app.attachments")
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 50_000_000
LINK_SECONDS = 120
KINDS = {"pdf": ("application/pdf", b"%PDF-"), "png": ("image/png", b"\x89PNG\r\n\x1a\n"), "jpg": ("image/jpeg", b"\xff\xd8\xff")}
CLEAN, INFECTED, NOT_SCANNED = "CLEAN", "INFECTED", "NOT_SCANNED"


def _wrong(message: str, message_km: str) -> AppException:
    return unprocessable("FILE_NOT_ACCEPTED", message, message_km, [{"field": "file", "message_en": message, "message_km": message_km}])


def _drawn_again(data: bytes, kind: str) -> bytes:
    try:
        with Image.open(io.BytesIO(data), formats=["PNG" if kind == "png" else "JPEG"]) as picture:
            if picture.width * picture.height > MAX_PIXELS:
                raise _wrong("The picture has more than 50 million pixels", "រូបភាពមានទំហំធំពេក")
            straight = ImageOps.exif_transpose(picture).convert("RGBA" if kind == "png" and "A" in picture.getbands() else "RGB")
    except AppException:
        raise
    except Exception:
        raise _wrong("The picture cannot be read", "មិនអាចអានរូបភាពបានទេ")
    clean, out = Image.new(straight.mode, straight.size), io.BytesIO()
    clean.paste(straight)
    clean.save(out, "PNG") if kind == "png" else clean.save(out, "JPEG", quality=90)
    return out.getvalue()


async def prepared(data: bytes, file_name: str) -> tuple[bytes, str, str]:
    """The bytes to keep, their type and extension. Name, extension and content must agree."""
    if len(data) > MAX_BYTES:
        raise _wrong("The file is larger than 10 MB", "ឯកសារធំជាង 10 MB")
    extension = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
    kind = "jpg" if extension == "jpeg" else extension
    if kind not in KINDS or not data.startswith(KINDS[kind][1]):
        raise _wrong("Only PDF, JPG and PNG files are accepted, and the content must fit the name", "ទទួលយកតែឯកសារ PDF, JPG និង PNG ហើយខ្លឹមសារត្រូវស៊ីគ្នានឹងឈ្មោះ")
    if kind == "pdf":
        if b"%%EOF" not in data[-2048:]:
            raise _wrong("The PDF is not complete", "ឯកសារ PDF មិនពេញលេញ")
    else:
        data = await asyncio.to_thread(_drawn_again, data, kind)
    return data, KINDS[kind][0], kind


async def scan(data: bytes) -> tuple[str, str]:
    """Asks the ClamAV service (INSTREAM). Without an answer the file stays NOT_SCANNED and nobody can accept or open it."""
    s = get_settings()
    if not s.SCANNER_HOST:
        return NOT_SCANNED, "No scanner is configured"
    writer = None
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(s.SCANNER_HOST, s.SCANNER_PORT), 5)
        writer.write(b"zINSTREAM\0")
        for start in range(0, len(data), 65536):
            part = data[start:start + 65536]
            writer.write(struct.pack("!I", len(part)) + part)
            await writer.drain()
        writer.write(struct.pack("!I", 0))
        await writer.drain()
        reply = (await asyncio.wait_for(reader.read(1000), 60)).decode(errors="replace").strip("\0\r\n ")
    except (OSError, asyncio.TimeoutError) as exc:
        logger.warning("The malware scanner does not answer: %s", type(exc).__name__)
        return NOT_SCANNED, "The scanner does not answer"
    finally:
        if writer:
            writer.close()
    if reply.endswith("OK"):
        return CLEAN, ""
    if reply.endswith("FOUND"):
        return INFECTED, reply.removeprefix("stream:").removesuffix("FOUND").strip()[:100]
    logger.warning("Unexpected answer of the malware scanner: %s", reply[:100])
    return NOT_SCANNED, "The scanner gave no result"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def new_key(tenant_id: uuid.UUID, kind: str) -> str:
    return f"evidence/{tenant_id}/{uuid.uuid4().hex}.{kind}"


# ─── Links that work for two minutes ───────────────────────────────────────
def make_link(file_id: uuid.UUID, tenant_id: uuid.UUID, user_id: uuid.UUID, kind: str = "evidence") -> str:
    """`kind` keeps a link to one sort of file from opening another one."""
    return data_cipher().encrypt(json.dumps({"kind": kind, "file": str(file_id), "tenant": str(tenant_id), "user": str(user_id)}).encode()).decode()


def read_link(grant: str, kinds: tuple[str, ...] = ("evidence",)) -> Optional[dict[str, Any]]:
    try:
        found = json.loads(data_cipher().decrypt(grant.encode(), ttl=LINK_SECONDS))
        if found["kind"] not in kinds:
            return None
        return {"kind": found["kind"], **{k: uuid.UUID(found[k]) for k in ("file", "tenant", "user")}}
    except (InvalidToken, ValueError, KeyError, TypeError):
        return None

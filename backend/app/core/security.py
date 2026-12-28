from datetime import datetime, timedelta, timezone
import base64
import hashlib
import hmac
import unicodedata
import secrets
import struct
import time
from typing import Any, Dict, Optional
import urllib.parse
import uuid
import jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings

settings = get_settings()

# SEC-001: Argon2id (memory_cost=65536 KiB, time_cost=3, parallelism=1)
_ph = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=1)


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def validate_password_strength(password: str) -> Optional[str]:
    """FR-008: Min 8 chars, >=1 upper, >=1 lower, >=1 digit, >=1 special."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not any(c.isupper() for c in password):
        return "Password must contain at least one uppercase letter."
    if not any(c.islower() for c in password):
        return "Password must contain at least one lowercase letter."
    if not any(c.isdigit() for c in password):
        return "Password must contain at least one digit."
    if not any(not c.isalnum() for c in password):
        return "Password must contain at least one special character."
    return None


# ─── Tokens: EdDSA with a key id (SEC-02) ──────────────────────────────────
def _signing_key(secret: str) -> tuple[str, Ed25519PrivateKey]:
    key = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f"token-signing:{secret}".encode()).digest())
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return hashlib.sha256(public).hexdigest()[:16], key


_KEYS = dict(_signing_key(s) for s in (settings.JWT_SECRET_KEY, settings.JWT_PREVIOUS_SECRET_KEY) if s)
_CURRENT_KID = _signing_key(settings.JWT_SECRET_KEY)[0]


def sign_token(claims: Dict[str, Any], lifetime: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {**claims, "jti": claims.get("jti") or str(uuid.uuid4()), "iat": int(now.timestamp()), "exp": int((now + lifetime).timestamp())}
    return jwt.encode(payload, _KEYS[_CURRENT_KID], algorithm="EdDSA", headers={"kid": _CURRENT_KID})


def decode_token(token: str) -> Dict[str, Any]:
    key = _KEYS.get(str(jwt.get_unverified_header(token).get("kid")))
    if key is None:
        raise jwt.InvalidTokenError("Unknown signing key")
    return jwt.decode(token, key.public_key(), algorithms=["EdDSA"])


def create_access_token(user_id: str, tenant_id: str, session_id: str) -> str:
    """Only who and which session. Rights and authority are read from the database on every request."""
    return sign_token({"sub": user_id, "tid": tenant_id, "sid": session_id, "type": "access"}, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def new_opaque_token() -> str:
    """Refresh tokens and download links are random text; the database keeps only their digest."""
    return secrets.token_urlsafe(32)


def data_cipher() -> Fernet:
    source = settings.DATA_ENCRYPTION_KEY or settings.JWT_SECRET_KEY
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(f"stored-data:{source}".encode()).digest()))


def match_key(tenant_id: str, value: str) -> str:
    """Compares identity numbers without storing them readable; the same number gives another key in another authority."""
    source = settings.DATA_ENCRYPTION_KEY or settings.JWT_SECRET_KEY
    return hmac.new(f"match:{source}:{tenant_id}".encode(), normal_number(value).encode(), hashlib.sha256).hexdigest()


def normal_number(value: str) -> str:
    """012 345-678, 012345678 and ០១២៣៤៥៦៧៨ are one number."""
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in value.upper() if c.isalnum())


def number_hint(value: str) -> str:
    """All that a screen shows of an identity number."""
    normal = normal_number(value)
    return "•••" + (normal[-3:] if len(normal) >= 7 else "")


def request_mark(text: str) -> str:
    """Recognises the same request again. Keyed, so nobody can guess an identity number from the stored mark."""
    return hmac.new(f"request:{settings.JWT_SECRET_KEY}".encode(), text.encode(), hashlib.sha256).hexdigest()


def _password_mark(password_hash: str) -> str:
    return hashlib.sha256(password_hash.encode()).hexdigest()[:24]


def create_change_token(user_id: str, password_hash: str) -> str:
    """For somebody who gave the right temporary password. It ends after 10 minutes or as soon as the password changes."""
    return sign_token({"sub": user_id, "type": "change", "mark": _password_mark(password_hash)}, timedelta(minutes=10))


def change_token_fits(payload: Dict[str, Any], password_hash: str) -> bool:
    return payload.get("type") == "change" and hmac.compare_digest(str(payload.get("mark")), _password_mark(password_hash))


def generate_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def generate_totp_code(secret: str, for_time: Optional[int] = None, step: int = 30) -> str:
    padded = secret.strip().upper()
    padded += "=" * ((8 - len(padded) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    counter = (for_time if for_time is not None else int(time.time())) // step
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{code_int % 1000000:06d}"


def verify_totp_code(secret: str, code: str, skew: int = 1) -> bool:
    clean = code.strip().replace(" ", "")
    if not secret or not clean.isdigit() or len(clean) != 6:
        return False
    now = int(time.time())
    for delta in range(-skew, skew + 1):
        if hmac.compare_digest(generate_totp_code(secret, now + delta * 30), clean):
            return True
    return False


def build_totp_uri(username: str, secret: str, issuer: str = "MBL") -> str:
    label = urllib.parse.quote(f"{issuer}:{username}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={urllib.parse.quote(issuer)}&digits=6&period=30"

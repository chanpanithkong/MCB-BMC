"""Rules for passwords and sessions, shared by the sign-in, the user list and `python -m app.set_password`."""
import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import unprocessable
from app.core.security import hash_password, validate_password_strength, verify_password
from app.models.auth import RefreshToken, User
from app.services.seed import SEED_USERS

DEMO_PASSWORDS = {row[1] for row in SEED_USERS}


def set_password(user: User, password: str, temporary: bool) -> None:
    """`temporary`: chosen by somebody else, so the person must replace it at the next sign-in."""
    problem = validate_password_strength(password)
    if problem:
        raise unprocessable("ERR_VALIDATION_FAILED", problem)
    if password in DEMO_PASSWORDS:
        raise unprocessable("ERR_DEMO_PASSWORD", "This password is published with the demo accounts. Choose another one.",
                            "ពាក្យសម្ងាត់នេះត្រូវបានផ្សាយជាមួយគណនីសាកល្បង។ សូមជ្រើសរើសមួយផ្សេងទៀត។")
    if user.password_hash and verify_password(password, user.password_hash):
        raise unprocessable("ERR_SAME_PASSWORD", "The new password must be different from the present one.",
                            "ពាក្យសម្ងាត់ថ្មីត្រូវតែខុសពីពាក្យសម្ងាត់បច្ចុប្បន្ន។")
    user.password_hash = hash_password(password)
    user.must_change_password = temporary


async def end_sessions(db: AsyncSession, user_id: uuid.UUID, keep: str = "") -> None:
    """Signs the person out everywhere, except in the session `keep`."""
    await db.execute(update(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.family_id != keep, RefreshToken.revoked.is_(False)).values(revoked=True))

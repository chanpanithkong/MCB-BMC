"""Rules for passwords, enrolment, sessions and grants, shared by sign-in, the screens and `python -m app.set_password`."""
import uuid
from datetime import date, timedelta
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import conflict, unprocessable
from app.core.rbac import NEVER_TOGETHER
from app.core.security import hash_password, validate_password_strength, verify_password
from app.models.auth import Grant, Role, User, UserSession
from app.models.base import utc_now
from app.services.seed_users import SEED_USERS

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


def enrolment_done(user: User) -> bool:
    """An own password, and a second factor unless this test system does not ask for one."""
    return bool(user.password_hash) and not user.must_change_password and (user.mfa_enabled or not get_settings().REQUIRE_MFA)


def mark_enrolled(user: User) -> None:
    if user.enrolled_at is None and enrolment_done(user):
        user.enrolled_at = utc_now()
        if user.state == "PENDING":
            user.state = "ENROLLED"


async def end_sessions(db: AsyncSession, user_id: uuid.UUID, keep: Optional[uuid.UUID] = None) -> int:
    """Signs the person out everywhere, except in the session `keep`. Works for the next request already."""
    stmt = update(UserSession).where(UserSession.user_id == user_id, UserSession.state == "ACTIVE")
    if keep:
        stmt = stmt.where(UserSession.id != keep)
    done = await db.execute(stmt.values(state="REVOKED", updated_at=utc_now(), row_version=UserSession.row_version + 1).execution_options(synchronize_session="fetch"))
    return done.rowcount


async def suspend(db: AsyncSession, user: User) -> int:
    """FR-009, FR-153: no session, no refresh and no released export of this person works any more."""
    from app.models.privacy import Disclosure

    user.is_active, user.state = False, "SUSPENDED"
    ended = await end_sessions(db, user.id)
    await db.execute(update(Disclosure).where(Disclosure.released_by == user.id, Disclosure.state == "RELEASED", Disclosure.consumed_at.is_(None))
                     .values(state="WITHDRAWN", grant_digest=None).execution_options(synchronize_session="fetch"))
    return ended


async def check_role_mix(db: AsyncSession, user_id: uuid.UUID, role: Role, today: date) -> None:
    """BR-IAM-03: intake or review and final authorization never meet in one account."""
    held = set((await db.execute(select(Role.code).join(Grant, Grant.role_id == Role.id)
                                 .where(Grant.user_id == user_id, Grant.state.in_(["ACTIVE", "WAITING"]), Grant.expires_on >= today))).scalars())
    for pair in NEVER_TOGETHER:
        if role.code in pair and held & (pair - {role.code}):
            raise conflict("ROLE_CONFLICT", f"{role.title} cannot be combined with {', '.join(sorted(held & (pair - {role.code})))} on one account.",
                           "តួនាទីនេះមិនអាចរួមជាមួយតួនាទីដែលគណនីនេះមានរួចហើយទេ។", {"held": sorted(held), "requested": role.code})


def next_year(day: date) -> date:
    return day + timedelta(days=365)

"""Sets the password of one account from the computer that runs the system: for the first administrator, or when nobody can sign in.

    docker compose exec backend python -m app.set_password admin
"""
import asyncio
import sys
from datetime import date, timedelta
from getpass import getpass

from sqlalchemy import select

import app.models  # noqa: F401
from app.core import tenancy
from app.core.database import AsyncSessionLocal
from app.core.exceptions import AppException, not_found
from app.models.auth import Grant, User
from app.services.accounts import end_sessions, set_password
from app.services.common import record_audit_log


async def change(db, username: str, password: str) -> None:
    """The account works again. The authenticator is connected anew at the next sign-in."""
    await tenancy.bind(db, "installation")
    user = (await db.execute(select(User).where(User.username == username.lower()))).scalar_one_or_none()
    if user is None:
        raise not_found(f"Account '{username}'")
    await tenancy.bind(db, "installation", user.tenant_id)
    set_password(user, password, temporary=False)
    user.is_active, user.state, user.failed_logins, user.locked_until = True, "ACTIVE", 0, None
    user.mfa_enabled, user.mfa_secret = False, None
    if user.is_installation_admin:       # the way back in when every grant has run out
        for grant in (await db.execute(select(Grant).where(Grant.user_id == user.id, Grant.authority_wide.is_(True)))).scalars():
            grant.state, grant.expires_on = "ACTIVE", max(grant.expires_on, date.today() + timedelta(days=365))
    await end_sessions(db, user.id)
    await record_audit_log(db, user_id=None, role_code=None, client_ip=None, endpoint="server console", action="PASSWORD_RESET", entity_type="users", entity_id=str(user.id), actor_ref="server console")
    await db.commit()


async def main() -> int:
    username = sys.argv[1] if len(sys.argv) > 1 else "admin"
    print(f"New password for '{username}': at least 8 characters with a capital letter, a small letter, a digit and a sign. Nothing shows while you type.")
    password = getpass("New password: ")
    if password != getpass("Again: "):
        print("The two are not the same. Nothing was changed.")
        return 1
    try:
        async with AsyncSessionLocal() as db:
            await change(db, username, password)
    except AppException as err:
        print(f"{err.message} Nothing was changed.")
        return 1
    print(f"Done. Sign in as '{username}' with the new password and connect an authenticator app.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

"""Sets the password of one account from the computer that runs the system: for the first administrator, or when nobody can sign in.

    docker compose exec backend python -m app.set_password admin
"""
import asyncio
from getpass import getpass
import sys

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.exceptions import AppException, not_found
import app.models  # noqa: F401
from app.models.auth import User
from app.services.accounts import end_sessions, set_password
from app.services.common import record_audit_log


async def change(db, username: str, password: str) -> None:
    user = (await db.execute(select(User).where(User.username == username))).scalar_one_or_none()
    if user is None:
        raise not_found(f"Account '{username}'")
    set_password(user, password, temporary=False)
    user.is_active = True
    await end_sessions(db, user.id)
    await record_audit_log(db, user_id=None, role_code=None, client_ip=None, endpoint="server console", action="PASSWORD_RESET",
                           entity_type="User", entity_id=str(user.id), new_values={"username": username})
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
    print(f"Done. Sign in as '{username}' with the new password.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

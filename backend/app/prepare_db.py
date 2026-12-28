"""Runs before the application, as the owner of the database (OWNER_DATABASE_URL): tables, row-level security, and the role
of the application, which owns nothing, sees one authority at a time and cannot change a recorded event (SEC-05, SEC-18).

    python -m app.prepare_db
"""
import asyncio
import re

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.database import Base
from app.models.base import TenantScoped
from app.services.upgrade import upgrade

APPEND_ONLY = {"events", "audit_logs"}
RULE = "(current_setting('app.scope', true) = 'installation' or (current_setting('app.scope', true) = 'tenant' and tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid))"


async def main() -> None:
    settings = get_settings()
    if not settings.OWNER_DATABASE_URL:
        raise SystemExit("OWNER_DATABASE_URL is not set")
    service = make_url(settings.DATABASE_URL)
    role, password = service.username or "", service.password or ""
    if not re.fullmatch(r"[a-z_][a-z0-9_]{0,40}", role) or not re.fullmatch(r"[A-Za-z0-9]{16,100}", password):
        raise SystemExit("DATABASE_URL needs a simple role name and a password of 16 or more letters and digits")
    if role == make_url(settings.OWNER_DATABASE_URL).username:
        raise SystemExit("The application must not run as the owner of the database (SRS Appendix J)")
    engine = create_async_engine(settings.OWNER_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.execute(text("select pg_advisory_xact_lock(471100)"))
        added = await conn.run_sync(upgrade)
        await conn.run_sync(Base.metadata.create_all)
        if added:
            print(f"Added to the tables of the version before: {', '.join(added)}")
        exists = await conn.scalar(text("select 1 from pg_roles where rolname = :r"), {"r": role})
        verb = "alter" if exists else "create"
        await conn.execute(text(f"{verb} role {role} login nosuperuser nocreatedb nocreaterole nobypassrls password '{password}'"))
        await conn.execute(text(f"grant usage on schema public to {role}"))
        await conn.execute(text(f"revoke create on schema public from public, {role}"))
        scoped = {m.local_table.name for m in Base.registry.mappers if issubclass(m.class_, TenantScoped)}
        for table in Base.metadata.sorted_tables:
            name = table.name
            await conn.execute(text(f'revoke all on "{name}" from {role}'))
            await conn.execute(text(f'grant select, insert{"" if name in APPEND_ONLY else ", update, delete"} on "{name}" to {role}'))
            if name in scoped:
                await conn.execute(text(f'alter table "{name}" enable row level security'))
                await conn.execute(text(f'drop policy if exists own_authority on "{name}"'))
                await conn.execute(text(f'create policy own_authority on "{name}" using {RULE} with check {RULE}'))
    await engine.dispose()
    print(f"Database ready: {len(Base.metadata.tables)} tables, {len(scoped)} with row-level security.")


if __name__ == "__main__":
    asyncio.run(main())

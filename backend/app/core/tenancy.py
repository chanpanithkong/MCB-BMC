"""One database, many authorities (SEC-05, SEC-29).

Every session has a scope in `session.info`:
  scope="none"          a request before sign-in is checked: no scoped row is readable
  scope="tenant"        a signed-in person: only rows of `tenant_id`, new rows are stamped with it
  scope="installation"  trusted server code (sign-in, start-up, background jobs) that sets the authority itself

The same three values go to PostgreSQL with every transaction, where row-level security repeats the check
for the unprivileged role of the application (app/prepare_db.py). SQLite has only the first line of defence.
"""
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional

from sqlalchemy import event, false, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import ORMExecuteState, Session, with_loader_criteria

from app.core.database import AsyncSessionLocal
from app.models.base import RecordMixin, TenantScoped, utc_now

SET_SCOPE = text("select set_config('app.tenant_id', :t, true), set_config('app.scope', :s, true)")


def _values(session: Session) -> dict[str, str]:
    return {"t": str(session.info.get("tenant_id") or ""), "s": session.info.get("scope", "installation")}


@event.listens_for(Session, "after_begin")
def _tell_database(session: Session, transaction, connection) -> None:
    if connection.dialect.name == "postgresql":
        connection.execute(SET_SCOPE, _values(session))


@event.listens_for(Session, "do_orm_execute")
def _only_own_rows(state: ORMExecuteState) -> None:
    scope = state.session.info.get("scope", "installation")
    if scope == "installation" or state.is_column_load or not (state.is_select or state.is_update or state.is_delete):
        return
    tenant_id = state.session.info.get("tenant_id")
    if scope == "tenant" and tenant_id:
        state.statement = state.statement.options(
            with_loader_criteria(TenantScoped, lambda cls: cls.tenant_id == tenant_id, include_aliases=True))
    else:
        state.statement = state.statement.options(with_loader_criteria(TenantScoped, lambda cls: false(), include_aliases=True))


@event.listens_for(Session, "before_flush")
def _stamp(session: Session, *_args) -> None:
    tenant_id, actor = session.info.get("tenant_id"), session.info.get("actor_id")
    scoped = session.info.get("scope") == "tenant"
    for obj in session.new:
        if isinstance(obj, TenantScoped):
            if obj.tenant_id is None:
                obj.tenant_id = tenant_id
            elif scoped and obj.tenant_id != tenant_id:
                raise PermissionError("A record of another authority cannot be written")
        if actor and getattr(obj, "created_by", False) is None:
            obj.created_by = actor
    for obj in session.dirty:
        if isinstance(obj, TenantScoped) and scoped and obj.tenant_id != tenant_id:
            raise PermissionError("A record of another authority cannot be written")
        if isinstance(obj, RecordMixin) and session.is_modified(obj, include_collections=False):
            obj.row_version = (obj.row_version or 0) + 1
            obj.updated_at = utc_now()
            if actor:
                obj.updated_by = actor


async def bind(db: AsyncSession, scope: str, tenant_id: Optional[uuid.UUID] = None, actor_id: Optional[uuid.UUID] = None) -> None:
    db.info.update(scope=scope, tenant_id=tenant_id, actor_id=actor_id)
    if db.in_transaction() and db.get_bind().dialect.name == "postgresql":
        await db.execute(SET_SCOPE, _values(db.sync_session))


@asynccontextmanager
async def tenant_session(tenant_id: uuid.UUID, actor_id: Optional[uuid.UUID] = None) -> AsyncIterator[AsyncSession]:
    """For background jobs and tests: a session that sees one authority only."""
    async with AsyncSessionLocal() as db:
        await bind(db, "tenant", tenant_id, actor_id)
        yield db


async def all_tenant_ids() -> list[uuid.UUID]:
    from app.models.auth import Tenant

    async with AsyncSessionLocal() as db:
        return list((await db.execute(select(Tenant.id).where(Tenant.state == "REGISTERED").order_by(Tenant.created_at))).scalars())

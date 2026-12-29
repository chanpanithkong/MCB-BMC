"""Brings the tables of an earlier version up to date before the application starts. Runs at every start, as the owner.

It only adds: missing columns and indexes, and the states that got their final names. Nothing is removed except the rule
"one row per licence year", which phase 2 replaces by "one open window per office and year"."""
import json
from typing import Any

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

from app.core.database import Base

# table -> state of phase 1 -> state of the module that now owns the table
STATES = {
    "customers": {"VERIFIED": "CHECKED"}, "identities": {"VERIFIED": "MATCHED"}, "addresses": {"VERIFIED": "CONFIRMED"},
    "companies": {"ACTIVE": "VERIFIED"}, "stores": {"ACTIVE": "CHECKED"}, "letters": {"LEGACY": "IMPORTED"},
}


def _default(column) -> Any:
    value = column.default.arg if column.default is not None else None
    return value(None) if callable(value) else value


def _literal(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + (json.dumps(value) if isinstance(value, (dict, list)) else str(value)).replace("'", "''") + "'"


def upgrade(conn: Connection) -> list[str]:
    """Does nothing on an empty database; create_all then makes everything."""
    seen, done = inspect(conn), []
    present, quote = set(seen.get_table_names()), conn.dialect.identifier_preparer.quote
    if conn.dialect.name == "postgresql" and "operation_years" in present:
        conn.execute(text("alter table operation_years drop constraint if exists uq_operation_year"))
    if present:       # whole new tables first, because new columns may point at them
        Base.metadata.create_all(conn)
    for table in Base.metadata.sorted_tables:
        if table.name not in present:
            continue
        have = {c["name"] for c in seen.get_columns(table.name)}
        for column in table.columns:
            if column.name in have:
                continue
            rule = f"{quote(column.name)} {column.type.compile(conn.dialect)}"
            for key in column.foreign_keys:
                target, _, field = key.target_fullname.partition(".")
                rule += f" references {quote(target)} ({quote(field)})"
            if not column.nullable:
                value = _default(column)
                if value is None:
                    raise RuntimeError(f"{table.name}.{column.name} needs a default to be added")
                rule += f" not null default {_literal(value)}"
            conn.execute(text(f"alter table {quote(table.name)} add column {rule}".replace(":", "\\:")))
            done.append(f"{table.name}.{column.name}")
        there = {i["name"] for i in seen.get_indexes(table.name)}
        for index in table.indexes:
            if index.name not in there:
                index.create(conn)
                done.append(str(index.name))
        state = "status" if table.name == "letters" else "state"
        for old, new in STATES.get(table.name, {}).items():
            conn.execute(text(f"update {quote(table.name)} set {state} = :new where {state} = :old"), {"new": new, "old": old})
    return done

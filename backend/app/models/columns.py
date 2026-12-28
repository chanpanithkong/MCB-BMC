"""Short forms for the many similar columns of the SRS tables."""
import uuid
from datetime import date, datetime
from typing import Any, Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import JSONType

Ref = Mapped[uuid.UUID]
OptRef = Mapped[Optional[uuid.UUID]]
Str = Mapped[str]
OptStr = Mapped[Optional[str]]
Int = Mapped[int]
OptInt = Mapped[Optional[int]]
Flag = Mapped[bool]
Day = Mapped[date]
OptDay = Mapped[Optional[date]]
Time = Mapped[datetime]
OptTime = Mapped[Optional[datetime]]
Json = Mapped[Any]


def fk(table: str, null: bool = False, **kw):
    return mapped_column(Uuid(as_uuid=True), ForeignKey(f"{table}.id", ondelete="RESTRICT"), nullable=null, index=True, **kw)


def uid(null: bool = True):
    return mapped_column(Uuid(as_uuid=True), nullable=null)


def text(n: int = 200, null: bool = False, index: bool = False, **kw):
    return mapped_column(String(n), nullable=null, index=index, **kw)


def long(null: bool = False, **kw):
    return mapped_column(Text, nullable=null, **kw)


def num(null: bool = False, **kw):
    return mapped_column(Integer, nullable=null, **kw)


def day(null: bool = False):
    return mapped_column(Date, nullable=null)


def time(null: bool = False, index: bool = False, **kw):
    return mapped_column(DateTime(timezone=True), nullable=null, index=index, **kw)


def flag(default: bool = False):
    return mapped_column(Boolean, default=default, nullable=False)


def js(default=dict, null: bool = False):
    return mapped_column(JSONType, default=default, nullable=null)

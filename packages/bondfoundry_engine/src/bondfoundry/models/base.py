"""Database model bases.

`Base` carries the int-PK + created/updated timestamps used by the
domain tables (instruments, trades, positions, curves, reports, jobs).
`BaseNoTimestamps` shares the same `metadata` but has no enforced
columns — used by control-plane tables (tenants, actors, portfolios,
audit_events) whose primary keys are strings or BIGSERIAL and whose
timestamp semantics are bespoke (e.g. append-only `ts` on audit events).
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

_shared_metadata = MetaData()


class Base(DeclarativeBase):
    """Domain-table base — int PK + created/updated timestamps."""

    metadata = _shared_metadata

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class BaseNoTimestamps(DeclarativeBase):
    """Control-plane base — shares metadata with Base but no inherited columns."""

    metadata = _shared_metadata


def value_enum(enum_cls: type[Enum]) -> SQLEnum:
    """Postgres ENUM column that stores the members' *values* (``"human"``), not names.

    The Alembic migrations created several enum types from the lowercase
    values; SQLAlchemy's default is to persist member names, which made
    inserts fail with "invalid input value for enum".
    """
    return SQLEnum(enum_cls, values_callable=lambda cls: [m.value for m in cls])

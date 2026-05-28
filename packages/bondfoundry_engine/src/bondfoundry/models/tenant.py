"""Tenant model — top of the multi-tenant ACL tree.

Every actor, portfolio, trade, position, and audit event is owned by a
tenant. Cross-tenant access is denied by repository filters and by the
policy gate's TENANT_SCOPE_VIOLATION clause.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import BaseNoTimestamps


class Tenant(BaseNoTimestamps):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Tenant(id={self.id!r}, name={self.name!r})>"

"""Portfolio + actor↔portfolio ACL.

Portfolios are tenant-scoped namespaces for trades, positions, and
reports. Access is granted explicitly via :class:`ActorPortfolioAccess`
rows; absence of a row is denial. Roles route to tiers via
``bondfoundry_policy.tiers.role_satisfies_tier``.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import CHAR, DateTime, ForeignKey, String, func
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseNoTimestamps


class PortfolioRole(str, Enum):
    VIEWER = "viewer"
    TRADER = "trader"
    MANAGER = "manager"


class Portfolio(BaseNoTimestamps):
    __tablename__ = "portfolios"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    base_ccy: Mapped[str] = mapped_column(CHAR(3), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    tenant = relationship("Tenant", lazy="select")
    access_grants = relationship(
        "ActorPortfolioAccess",
        back_populates="portfolio",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:
        return f"<Portfolio(id={self.id!r}, ccy={self.base_ccy})>"


class ActorPortfolioAccess(BaseNoTimestamps):
    __tablename__ = "actor_portfolio_access"

    actor_id: Mapped[str] = mapped_column(
        String(200), ForeignKey("actors.id"), primary_key=True
    )
    portfolio_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("portfolios.id"), primary_key=True
    )
    role: Mapped[PortfolioRole] = mapped_column(
        SQLEnum(PortfolioRole), nullable=False
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    actor = relationship("Actor", back_populates="portfolio_access", lazy="select")
    portfolio = relationship("Portfolio", back_populates="access_grants", lazy="select")

"""Per-portfolio policy overrides — read by the policy gate at request time.

Overrides are keyed by portfolio id. Empty values fall back to the
global defaults from ``config/policy.yaml`` resolved at startup.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from .base import BaseNoTimestamps


class PortfolioPolicy(BaseNoTimestamps):
    __tablename__ = "portfolio_policies"

    portfolio_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("portfolios.id"), primary_key=True
    )
    materiality_usd: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    require_rationale_usd: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    llm_blocked_tools: Mapped[list[str]] = mapped_column(
        ARRAY(String(64)), nullable=False, server_default="{}"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    updated_by: Mapped[str] = mapped_column(
        String(200), ForeignKey("actors.id"), nullable=False
    )

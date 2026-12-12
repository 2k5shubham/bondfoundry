"""Trade model."""

from datetime import date
from decimal import Decimal
from enum import Enum

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, value_enum


class TradeSide(str, Enum):
    """Trade side."""

    BUY = "BUY"
    SELL = "SELL"


class TradeSource(str, Enum):
    """Source of trade data."""

    API = "api"
    CSV = "csv"
    QUEUE = "queue"
    MANUAL = "manual"


class Trade(Base):
    """Trade model representing executed transactions."""

    __tablename__ = "trades"

    # Tenant + portfolio references (multi-tenant ACL)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id"), nullable=False, index=True
    )
    portfolio_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("portfolios.id"), nullable=False, index=True
    )
    isin: Mapped[str] = mapped_column(
        String(12), ForeignKey("instruments.isin"), nullable=False, index=True
    )

    # Trade details
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    settle_date: Mapped[date] = mapped_column(Date, nullable=False)
    side: Mapped[TradeSide] = mapped_column(SQLEnum(TradeSide), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)

    # Optional fields
    counterparty: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[TradeSource] = mapped_column(
        value_enum(TradeSource), nullable=False, default=TradeSource.API
    )

    # Relationships
    instrument = relationship("Instrument", lazy="select")

    def __repr__(self) -> str:
        return (
            f"<Trade(id={self.id}, isin={self.isin}, side={self.side}, quantity={self.quantity})>"
        )

    @property
    def signed_quantity(self) -> Decimal:
        """Get signed quantity (positive for BUY, negative for SELL)."""
        return self.quantity if self.side == TradeSide.BUY else -self.quantity

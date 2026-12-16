"""Position model."""

from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Position(Base):
    """Position model representing aggregated holdings."""

    __tablename__ = "positions"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "portfolio_id",
            "isin",
            "as_of",
            name="uq_positions_tenant_portfolio_isin_date",
        ),
    )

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

    # Position details
    as_of: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    cost_basis: Mapped[Decimal | None] = mapped_column(Numeric(15, 4), nullable=True)

    # Relationships
    instrument = relationship("Instrument", lazy="select")

    def __repr__(self) -> str:
        return f"<Position(portfolio_id={self.portfolio_id}, isin={self.isin}, quantity={self.quantity})>"

    @property
    def is_long(self) -> bool:
        """Check if position is long."""
        return self.quantity > 0

    @property
    def is_short(self) -> bool:
        """Check if position is short."""
        return self.quantity < 0

    @property
    def is_flat(self) -> bool:
        """Check if position is flat."""
        return self.quantity == 0

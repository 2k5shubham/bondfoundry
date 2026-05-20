"""Instrument model."""

from datetime import date
from decimal import Decimal
from enum import Enum

from sqlalchemy import Date, Numeric, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CouponFrequency(str, Enum):
    """Coupon payment frequency."""
    ANNUAL = "annual"
    SEMIANNUAL = "semiannual"
    QUARTERLY = "quarterly"
    MONTHLY = "monthly"


class DayCountConvention(str, Enum):
    """Day count conventions for bond calculations."""
    ACT_ACT = "ACT/ACT"
    ACT_360 = "ACT/360"
    ACT_365 = "ACT/365"
    THIRTY_E_360 = "30E/360"
    THIRTY_360 = "30/360"


class InstrumentType(str, Enum):
    """Type of fixed-income instrument."""
    FIXED = "fixed"  # Fixed coupon bond
    FLOATING = "floating"  # Floating rate note (FRN)
    ZERO_COUPON = "zero_coupon"  # Zero coupon bond
    INFLATION_LINKED = "inflation_linked"  # Inflation-linked bond


class ReferenceRate(str, Enum):
    """Reference rates for floating rate instruments."""
    SOFR = "SOFR"  # Secured Overnight Financing Rate
    EURIBOR = "EURIBOR"  # Euro Interbank Offered Rate
    SONIA = "SONIA"  # Sterling Overnight Index Average
    ESTR = "ESTR"  # Euro Short-Term Rate
    LIBOR = "LIBOR"  # Legacy LIBOR (deprecated)


class InflationIndex(str, Enum):
    """Inflation indices for inflation-linked bonds."""
    CPI_U = "CPI-U"  # US Consumer Price Index for All Urban Consumers
    HICP = "HICP"  # Eurozone Harmonized Index of Consumer Prices
    RPI = "RPI"  # UK Retail Price Index
    CPI_UK = "CPI-UK"  # UK Consumer Price Index


class Instrument(Base):
    """Instrument model representing bonds and fixed-income securities."""

    __tablename__ = "instruments"

    # Primary identifier
    isin: Mapped[str] = mapped_column(String(12), unique=True, nullable=False, index=True)

    # Basic information
    issuer: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)

    # Instrument type (fixed, floating, zero coupon, inflation-linked)
    instrument_type: Mapped[InstrumentType] = mapped_column(
        SQLEnum(InstrumentType), nullable=False, default=InstrumentType.FIXED
    )

    # Coupon details (for fixed rate bonds)
    coupon: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False)
    frequency: Mapped[CouponFrequency] = mapped_column(
        SQLEnum(CouponFrequency), nullable=False
    )
    day_count: Mapped[DayCountConvention] = mapped_column(
        SQLEnum(DayCountConvention), nullable=False
    )

    # Floating rate note (FRN) fields
    reference_rate: Mapped[ReferenceRate | None] = mapped_column(
        SQLEnum(ReferenceRate), nullable=True
    )
    spread_bps: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 4), nullable=True
    )  # Spread over reference rate in basis points

    # Inflation-linked bond fields
    inflation_index: Mapped[InflationIndex | None] = mapped_column(
        SQLEnum(InflationIndex), nullable=True
    )  # Inflation index used for principal adjustment
    base_cpi: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 4), nullable=True
    )  # Base CPI at issuance (index ratio = current_cpi / base_cpi)
    index_lag_months: Mapped[int | None] = mapped_column(
        nullable=True
    )  # Lag in months for inflation index (typically 2-3)
    deflation_floor: Mapped[bool] = mapped_column(
        nullable=False, default=True
    )  # If True, principal cannot fall below face value

    # Dates
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    maturity_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Financial details
    face_value: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=100
    )

    # Optional fields
    calendar: Mapped[str | None] = mapped_column(String(50), nullable=True)

    @property
    def is_floating_rate(self) -> bool:
        """Check if instrument is a floating rate note."""
        return self.instrument_type == InstrumentType.FLOATING

    @property
    def is_fixed_rate(self) -> bool:
        """Check if instrument is a fixed rate bond."""
        return self.instrument_type == InstrumentType.FIXED

    @property
    def is_inflation_linked(self) -> bool:
        """Check if instrument is an inflation-linked bond."""
        return self.instrument_type == InstrumentType.INFLATION_LINKED

    def __repr__(self) -> str:
        type_val = self.instrument_type.value if self.instrument_type else "fixed"
        return f"<Instrument(isin={self.isin}, issuer={self.issuer}, type={type_val})>"

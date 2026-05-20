"""Instrument model."""

from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Date, Numeric, String, Enum as SQLEnum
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


class Instrument(Base):
    """Instrument model representing bonds and fixed-income securities."""
    
    __tablename__ = "instruments"
    
    # Primary identifier
    isin: Mapped[str] = mapped_column(String(12), unique=True, nullable=False, index=True)
    
    # Basic information
    issuer: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    
    # Coupon details
    coupon: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False)
    frequency: Mapped[CouponFrequency] = mapped_column(
        SQLEnum(CouponFrequency), nullable=False
    )
    day_count: Mapped[DayCountConvention] = mapped_column(
        SQLEnum(DayCountConvention), nullable=False
    )
    
    # Dates
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    maturity_date: Mapped[date] = mapped_column(Date, nullable=False)
    
    # Financial details
    face_value: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=100
    )
    
    # Optional fields
    calendar: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    def __repr__(self) -> str:
        return f"<Instrument(isin={self.isin}, issuer={self.issuer})>"

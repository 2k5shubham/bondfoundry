"""Report models."""

from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any

from sqlalchemy import Date, ForeignKey, JSON, Numeric, String, Enum as SQLEnum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class ReportType(str, Enum):
    """Type of report."""
    EOD = "eod"
    SCENARIO = "scenario"
    INTRADAY = "intraday"


class ReportStatus(str, Enum):
    """Status of report generation."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Report(Base):
    """Report header model."""
    
    __tablename__ = "reports"
    
    # Report identification
    portfolio_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    as_of: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    type: Mapped[ReportType] = mapped_column(SQLEnum(ReportType), nullable=False)
    
    # Report metadata
    status: Mapped[ReportStatus] = mapped_column(
        SQLEnum(ReportStatus), nullable=False, default=ReportStatus.PENDING
    )
    payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Optional job reference
    job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("jobs.id"), nullable=True, index=True
    )
    
    # Relationships
    items = relationship("ReportItem", back_populates="report", cascade="all, delete-orphan")
    job = relationship("Job", lazy="select")
    
    def __repr__(self) -> str:
        return f"<Report(id={self.id}, portfolio_id={self.portfolio_id}, type={self.type}, status={self.status})>"


class ReportItem(Base):
    """Individual report item (per instrument metrics)."""
    
    __tablename__ = "report_items"
    
    # Foreign key reference
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    
    # Instrument reference
    isin: Mapped[str] = mapped_column(
        String(12), ForeignKey("instruments.isin"), nullable=False, index=True
    )
    
    # Metrics
    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    clean_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    dirty_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    accrued_interest: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    market_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2), nullable=True)
    dv01: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 4), nullable=True)
    duration: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    
    # Relationships
    report = relationship("Report", back_populates="items")
    instrument = relationship("Instrument", lazy="select")
    
    def __repr__(self) -> str:
        return f"<ReportItem(report_id={self.report_id}, isin={self.isin}, market_value={self.market_value})>"

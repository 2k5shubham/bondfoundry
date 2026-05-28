"""Unit tests for SQLAlchemy models."""

import pytest
from datetime import date
from decimal import Decimal

from bondfoundry.models import (
    Instrument, Trade, Position, Curve, CurvePoint, Report, ReportItem, Job
)
from bondfoundry.models.instrument import CouponFrequency, DayCountConvention
from bondfoundry.models.trade import TradeSide, TradeSource
from bondfoundry.models.curve import CurveType, CurveSource
from bondfoundry.models.report import ReportType, ReportStatus
from bondfoundry.models.job import JobType, JobStatus


class TestInstrument:
    """Test Instrument model."""
    
    def test_create_instrument(self):
        """Test creating an instrument."""
        instrument = Instrument(
            isin="US912828XG55",
            issuer="US Treasury",
            currency="USD",
            coupon=Decimal("2.5"),
            frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2022, 1, 15),
            maturity_date=date(2025, 1, 15),
            face_value=Decimal("100")
        )
        
        assert instrument.isin == "US912828XG55"
        assert instrument.issuer == "US Treasury"
        assert instrument.currency == "USD"
        assert instrument.coupon == Decimal("2.5")
        assert instrument.frequency == CouponFrequency.SEMIANNUAL
        assert instrument.day_count == DayCountConvention.ACT_ACT
    
    def test_instrument_repr(self):
        """Test instrument string representation."""
        instrument = Instrument(
            isin="US912828XG55",
            issuer="US Treasury",
            currency="USD",
            coupon=Decimal("2.5"),
            frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2022, 1, 15),
            maturity_date=date(2025, 1, 15)
        )
        
        repr_str = repr(instrument)
        assert "US912828XG55" in repr_str
        assert "US Treasury" in repr_str


class TestTrade:
    """Test Trade model."""
    
    def test_create_trade(self):
        """Test creating a trade."""
        trade = Trade(
            portfolio_id="FUND001",
            isin="US912828XG55",
            trade_date=date(2024, 1, 15),
            settle_date=date(2024, 1, 17),
            side=TradeSide.BUY,
            quantity=Decimal("1000000"),
            price=Decimal("98.5"),
            currency="USD",
            source=TradeSource.API
        )
        
        assert trade.portfolio_id == "FUND001"
        assert trade.isin == "US912828XG55"
        assert trade.side == TradeSide.BUY
        assert trade.quantity == Decimal("1000000")
        assert trade.price == Decimal("98.5")
    
    def test_signed_quantity_buy(self):
        """Test signed quantity for buy trade."""
        trade = Trade(
            portfolio_id="FUND001",
            isin="US912828XG55",
            trade_date=date(2024, 1, 15),
            settle_date=date(2024, 1, 17),
            side=TradeSide.BUY,
            quantity=Decimal("1000000"),
            price=Decimal("98.5"),
            currency="USD"
        )
        
        assert trade.signed_quantity == Decimal("1000000")
    
    def test_signed_quantity_sell(self):
        """Test signed quantity for sell trade."""
        trade = Trade(
            portfolio_id="FUND001",
            isin="US912828XG55",
            trade_date=date(2024, 1, 15),
            settle_date=date(2024, 1, 17),
            side=TradeSide.SELL,
            quantity=Decimal("1000000"),
            price=Decimal("98.5"),
            currency="USD"
        )
        
        assert trade.signed_quantity == Decimal("-1000000")


class TestPosition:
    """Test Position model."""
    
    def test_create_position(self):
        """Test creating a position."""
        position = Position(
            portfolio_id="FUND001",
            isin="US912828XG55",
            as_of=date(2024, 1, 15),
            quantity=Decimal("5000000"),
            cost_basis=Decimal("98.75")
        )
        
        assert position.portfolio_id == "FUND001"
        assert position.isin == "US912828XG55"
        assert position.quantity == Decimal("5000000")
        assert position.cost_basis == Decimal("98.75")
    
    def test_is_long(self):
        """Test is_long property."""
        position = Position(
            portfolio_id="FUND001",
            isin="US912828XG55",
            as_of=date(2024, 1, 15),
            quantity=Decimal("5000000")
        )
        
        assert position.is_long is True
        assert position.is_short is False
        assert position.is_flat is False
    
    def test_is_short(self):
        """Test is_short property."""
        position = Position(
            portfolio_id="FUND001",
            isin="US912828XG55",
            as_of=date(2024, 1, 15),
            quantity=Decimal("-1000000")
        )
        
        assert position.is_long is False
        assert position.is_short is True
        assert position.is_flat is False
    
    def test_is_flat(self):
        """Test is_flat property."""
        position = Position(
            portfolio_id="FUND001",
            isin="US912828XG55",
            as_of=date(2024, 1, 15),
            quantity=Decimal("0")
        )
        
        assert position.is_long is False
        assert position.is_short is False
        assert position.is_flat is True


class TestCurve:
    """Test Curve model."""
    
    def test_create_curve(self):
        """Test creating a curve."""
        curve = Curve(
            date=date(2024, 1, 15),
            currency="USD",
            type=CurveType.PAR,
            source=CurveSource.ECB
        )
        
        assert curve.date == date(2024, 1, 15)
        assert curve.currency == "USD"
        assert curve.type == CurveType.PAR
        assert curve.source == CurveSource.ECB


class TestCurvePoint:
    """Test CurvePoint model."""
    
    def test_create_curve_point(self):
        """Test creating a curve point."""
        point = CurvePoint(
            curve_id=1,
            term=Decimal("2.0"),
            maturity_date=date(2026, 1, 15),
            rate=Decimal("0.025")
        )
        
        assert point.curve_id == 1
        assert point.term == Decimal("2.0")
        assert point.rate == Decimal("0.025")
    
    def test_rate_percent_property(self):
        """Test rate percent property."""
        point = CurvePoint(
            curve_id=1,
            term=Decimal("2.0"),
            maturity_date=date(2026, 1, 15),
            rate=Decimal("0.025")
        )
        
        assert point.rate_percent == Decimal("2.5")


class TestReport:
    """Test Report model."""
    
    def test_create_report(self):
        """Test creating a report."""
        report = Report(
            portfolio_id="FUND001",
            as_of=date(2024, 1, 15),
            type=ReportType.EOD,
            status=ReportStatus.COMPLETED
        )
        
        assert report.portfolio_id == "FUND001"
        assert report.as_of == date(2024, 1, 15)
        assert report.type == ReportType.EOD
        assert report.status == ReportStatus.COMPLETED


class TestReportItem:
    """Test ReportItem model."""
    
    def test_create_report_item(self):
        """Test creating a report item."""
        item = ReportItem(
            report_id=1,
            isin="US912828XG55",
            quantity=Decimal("5000000"),
            clean_price=Decimal("98.5"),
            dirty_price=Decimal("99.2"),
            market_value=Decimal("4960000"),
            dv01=Decimal("125.5"),
            duration=Decimal("2.8")
        )
        
        assert item.report_id == 1
        assert item.isin == "US912828XG55"
        assert item.quantity == Decimal("5000000")
        assert item.market_value == Decimal("4960000")


class TestJob:
    """Test Job model."""
    
    def test_create_job(self):
        """Test creating a job."""
        job = Job(
            type=JobType.RUN_EOD,
            status=JobStatus.PENDING,
            payload={"portfolio_id": "FUND001", "as_of": "2024-01-15"}
        )
        
        assert job.type == JobType.RUN_EOD
        assert job.status == JobStatus.PENDING
        assert job.payload["portfolio_id"] == "FUND001"
    
    def test_is_terminal_completed(self):
        """Test is_terminal for completed job."""
        job = Job(
            type=JobType.RUN_EOD,
            status=JobStatus.COMPLETED
        )
        
        assert job.is_terminal is True
    
    def test_is_terminal_running(self):
        """Test is_terminal for running job."""
        job = Job(
            type=JobType.RUN_EOD,
            status=JobStatus.RUNNING
        )
        
        assert job.is_terminal is False
    
    def test_duration_seconds_none(self):
        """Test duration_seconds when no timing info."""
        job = Job(
            type=JobType.RUN_EOD,
            status=JobStatus.PENDING
        )
        
        assert job.duration_seconds is None

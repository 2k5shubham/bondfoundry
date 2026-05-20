"""Domain protocols (interfaces)."""

from abc import abstractmethod
from datetime import date
from decimal import Decimal
from typing import Protocol, List, Optional

from .entities import YieldCurve, PricingResult, RiskMeasures, Cashflow, ScenarioShift
from ..models import Instrument, Position


class CurveProvider(Protocol):
    """Protocol for yield curve data providers."""
    
    @abstractmethod
    async def get_curve(self, date: date, currency: str) -> Optional[YieldCurve]:
        """Fetch yield curve for a specific date and currency."""
        ...
    
    @abstractmethod
    async def get_latest_curve(self, currency: str) -> Optional[YieldCurve]:
        """Fetch the latest available curve for a currency."""
        ...


class CashflowEngine(Protocol):
    """Protocol for generating bond cashflows."""
    
    @abstractmethod
    def generate_cashflows(
        self, 
        instrument: Instrument, 
        as_of: date
    ) -> List[Cashflow]:
        """Generate cashflows for an instrument from a given date."""
        ...


class PricingEngine(Protocol):
    """Protocol for bond pricing calculations."""
    
    @abstractmethod
    def price_bond(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        settlement_date: Optional[date] = None
    ) -> PricingResult:
        """Price a bond using the given yield curve."""
        ...
    
    @abstractmethod
    def price_portfolio(
        self,
        positions: List[Position],
        curves: dict[str, YieldCurve],  # currency -> curve
        as_of: date
    ) -> List[PricingResult]:
        """Price multiple positions with appropriate curves."""
        ...


class RiskEngine(Protocol):
    """Protocol for risk calculations."""
    
    @abstractmethod
    def calculate_dv01(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        position_size: Decimal = Decimal("1")
    ) -> Decimal:
        """Calculate DV01 (dollar value of 1bp shift)."""
        ...
    
    @abstractmethod
    def calculate_duration(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date
    ) -> Decimal:
        """Calculate modified duration."""
        ...
    
    @abstractmethod
    def calculate_risk_measures(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        position_size: Decimal = Decimal("1")
    ) -> RiskMeasures:
        """Calculate comprehensive risk measures."""
        ...
    
    @abstractmethod
    def run_scenario(
        self,
        positions: List[Position],
        base_curves: dict[str, YieldCurve],
        shift: ScenarioShift,
        as_of: date
    ) -> dict[str, Decimal]:  # isin -> pnl
        """Run scenario analysis on portfolio."""
        ...


class PositionAggregator(Protocol):
    """Protocol for position aggregation."""
    
    @abstractmethod
    async def aggregate_positions(
        self,
        portfolio_id: str,
        as_of: date
    ) -> List[Position]:
        """Aggregate trades into positions for a given date."""
        ...
    
    @abstractmethod
    async def update_position(
        self,
        portfolio_id: str,
        isin: str,
        as_of: date
    ) -> Optional[Position]:
        """Update a single position based on trades."""
        ...


class ReportGenerator(Protocol):
    """Protocol for generating reports."""
    
    @abstractmethod
    async def generate_eod_report(
        self,
        portfolio_id: str,
        as_of: date
    ) -> int:  # report_id
        """Generate end-of-day report."""
        ...
    
    @abstractmethod
    async def generate_scenario_report(
        self,
        portfolio_id: str,
        as_of: date,
        shift: ScenarioShift
    ) -> int:  # report_id
        """Generate scenario analysis report."""
        ...

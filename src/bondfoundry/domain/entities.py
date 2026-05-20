"""Domain entities and value objects."""

from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Literal

from pydantic import BaseModel, Field


class CashflowType(str, Enum):
    """Type of cashflow."""
    COUPON = "coupon"
    PRINCIPAL = "principal"


class Cashflow(BaseModel):
    """Represents a bond cashflow."""
    
    payment_date: date
    amount: Decimal = Field(gt=0)
    type: CashflowType
    
    class Config:
        frozen = True


class PricingResult(BaseModel):
    """Result of bond pricing calculation."""
    
    isin: str
    as_of: date
    clean_price: Decimal = Field(ge=0)
    dirty_price: Decimal = Field(ge=0)
    accrued_interest: Decimal = Field(ge=0)
    yield_to_maturity: Optional[Decimal] = None
    
    class Config:
        frozen = True
    
    @property
    def price_difference(self) -> Decimal:
        """Difference between dirty and clean price."""
        return self.dirty_price - self.clean_price


class RiskMeasures(BaseModel):
    """Risk metrics for a bond or portfolio."""
    
    dv01: Decimal  # Dollar value of a 01 (1bp shift)
    duration: Decimal = Field(ge=0)  # Modified duration
    scenario_pnl: Optional[Dict[str, Decimal]] = None
    convexity: Optional[Decimal] = None
    
    class Config:
        frozen = True


class CurvePoint(BaseModel):
    """Individual point on a yield curve."""
    
    term: Decimal = Field(gt=0)  # Years
    rate: Decimal  # As decimal (e.g., 0.05 for 5%)
    maturity_date: date
    
    class Config:
        frozen = True
    
    @property
    def rate_percent(self) -> Decimal:
        """Rate as percentage."""
        return self.rate * 100


class YieldCurve(BaseModel):
    """Yield curve with interpolation capabilities."""
    
    date: date
    currency: str = Field(min_length=3, max_length=3)
    points: List[CurvePoint] = Field(min_length=1)
    type: Literal["PAR", "ZERO", "SPOT", "FORWARD"] = "PAR"
    
    class Config:
        frozen = True
    
    @property
    def terms(self) -> List[Decimal]:
        """Get all terms in ascending order."""
        return sorted([p.term for p in self.points])
    
    def get_rate(self, term: Decimal) -> Decimal:
        """Get interpolated rate for a given term."""
        # Simple linear interpolation for now
        # In production, would use more sophisticated methods
        
        sorted_points = sorted(self.points, key=lambda p: p.term)
        
        # Exact match
        for point in sorted_points:
            if point.term == term:
                return point.rate
        
        # Find surrounding points
        lower_point = None
        upper_point = None
        
        for point in sorted_points:
            if point.term < term:
                lower_point = point
            elif point.term > term and upper_point is None:
                upper_point = point
                break
        
        # Extrapolation
        if lower_point is None:
            return sorted_points[0].rate
        if upper_point is None:
            return sorted_points[-1].rate
        
        # Linear interpolation
        weight = (term - lower_point.term) / (upper_point.term - lower_point.term)
        return lower_point.rate + weight * (upper_point.rate - lower_point.rate)
    
    def discount_factor(self, term: Decimal) -> Decimal:
        """Calculate discount factor for a given term."""
        rate = self.get_rate(term)
        return Decimal(1) / ((Decimal(1) + rate) ** term)


class ScenarioShift(BaseModel):
    """Defines a scenario shift to apply to yield curves."""
    
    name: str
    shift_type: Literal["parallel", "twist", "butterfly", "custom"]
    magnitude: Decimal  # In basis points
    term_structure: Optional[Dict[Decimal, Decimal]] = None  # For custom shifts
    
    class Config:
        frozen = True

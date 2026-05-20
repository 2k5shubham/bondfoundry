"""Position API schemas."""

from datetime import date
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class PositionResponse(BaseModel):
    """Schema for position response."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "portfolio_id": "FUND001",
                "isin": "US912828XG55",
                "as_of": "2024-01-15",
                "quantity": 1000000,
                "cost_basis": 98.5,
                "is_long": True,
                "is_short": False,
                "is_flat": False
            }
        }
    )

    id: int = Field(description="Internal position ID")
    portfolio_id: str = Field(description="Portfolio identifier")
    isin: str = Field(description="Instrument ISIN")
    as_of: date = Field(description="Position as-of date")
    quantity: Decimal = Field(description="Net position quantity")
    cost_basis: Optional[Decimal] = Field(description="Average cost basis")

    # Computed properties from model
    is_long: bool = Field(description="Whether position is long")
    is_short: bool = Field(description="Whether position is short")
    is_flat: bool = Field(description="Whether position is flat")


class PositionFilter(BaseModel):
    """Schema for position filtering."""
    
    portfolio_id: str = Field(min_length=1, max_length=50, description="Portfolio to filter by")
    as_of: Optional[date] = Field(default=None, description="Position date (defaults to latest)")
    isin: Optional[str] = Field(default=None, min_length=12, max_length=12, description="Filter by instrument")
    min_quantity: Optional[Decimal] = Field(default=None, description="Minimum absolute quantity")
    active_only: bool = Field(default=False, description="Only return non-zero positions")


class PositionSummary(BaseModel):
    """Summary of positions for a portfolio."""
    
    portfolio_id: str = Field(description="Portfolio identifier")
    as_of: date = Field(description="Position as-of date") 
    total_positions: int = Field(description="Total number of positions")
    active_positions: int = Field(description="Number of non-zero positions")
    long_positions: int = Field(description="Number of long positions")
    short_positions: int = Field(description="Number of short positions")

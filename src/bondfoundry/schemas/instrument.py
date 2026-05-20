"""Instrument API schemas."""

from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict

from ..models.instrument import CouponFrequency, DayCountConvention


class InstrumentBase(BaseModel):
    """Base instrument fields."""
    
    issuer: str = Field(min_length=1, max_length=255, description="Bond issuer name")
    currency: str = Field(min_length=3, max_length=3, description="ISO currency code")
    coupon: Decimal = Field(ge=0, le=100, description="Annual coupon rate as percentage")
    frequency: CouponFrequency = Field(description="Coupon payment frequency")
    day_count: DayCountConvention = Field(description="Day count convention")
    issue_date: date = Field(description="Bond issue date")
    maturity_date: date = Field(description="Bond maturity date")
    face_value: Decimal = Field(default=Decimal("100"), ge=0, description="Face value per bond")
    calendar: Optional[str] = Field(default=None, max_length=50, description="Holiday calendar")


class InstrumentCreate(InstrumentBase):
    """Schema for creating a new instrument."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "isin": "US912828XG55",
                "issuer": "US Treasury",
                "currency": "USD",
                "coupon": 2.5,
                "frequency": "semiannual",
                "day_count": "ACT/ACT",
                "issue_date": "2022-01-15",
                "maturity_date": "2025-01-15",
                "face_value": 100,
                "calendar": "US"
            }
        }
    )
    
    isin: str = Field(min_length=12, max_length=12, description="ISIN identifier")


class InstrumentUpdate(InstrumentBase):
    """Schema for updating an instrument."""
    
    # All fields are optional for updates
    issuer: Optional[str] = Field(default=None, min_length=1, max_length=255)
    currency: Optional[str] = Field(default=None, min_length=3, max_length=3)
    coupon: Optional[Decimal] = Field(default=None, ge=0, le=100)
    frequency: Optional[CouponFrequency] = None
    day_count: Optional[DayCountConvention] = None
    issue_date: Optional[date] = None
    maturity_date: Optional[date] = None
    face_value: Optional[Decimal] = Field(default=None, ge=0)
    calendar: Optional[str] = Field(default=None, max_length=50)


class InstrumentResponse(InstrumentBase):
    """Schema for instrument response."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "isin": "US912828XG55",
                "issuer": "US Treasury",
                "currency": "USD",
                "coupon": 2.5,
                "frequency": "semiannual",
                "day_count": "ACT/ACT",
                "issue_date": "2022-01-15",
                "maturity_date": "2025-01-15",
                "face_value": 100,
                "calendar": "US",
                "created_at": "2024-01-15",
                "updated_at": "2024-01-15"
            }
        }
    )

    id: int = Field(description="Internal ID")
    isin: str = Field(description="ISIN identifier")
    created_at: date = Field(description="Creation timestamp")
    updated_at: date = Field(description="Last update timestamp")


class InstrumentSearch(BaseModel):
    """Schema for instrument search parameters."""
    
    query: Optional[str] = Field(default=None, min_length=1, max_length=100, description="Search term for ISIN or issuer")
    currency: Optional[str] = Field(default=None, min_length=3, max_length=3, description="Filter by currency")
    issuer: Optional[str] = Field(default=None, min_length=1, max_length=255, description="Filter by issuer")
    maturity_from: Optional[date] = Field(default=None, description="Minimum maturity date")
    maturity_to: Optional[date] = Field(default=None, description="Maximum maturity date")


class BulkInstrumentUpload(BaseModel):
    """Schema for bulk instrument upload."""
    
    instruments: List[InstrumentCreate] = Field(min_length=1, max_length=1000, description="List of instruments to create")
    overwrite_existing: bool = Field(default=False, description="Whether to update existing instruments")


class BulkInstrumentResponse(BaseModel):
    """Response for bulk instrument upload."""
    
    created: int = Field(description="Number of instruments created")
    updated: int = Field(description="Number of instruments updated")
    errors: List[str] = Field(description="List of error messages for failed uploads")
    total: int = Field(description="Total number of instruments processed")

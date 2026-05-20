"""Common schemas used across API endpoints."""

from typing import Any, Dict, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field, ConfigDict

T = TypeVar("T")


class ErrorResponse(BaseModel):
    """Standard error response."""
    
    model_config = ConfigDict(frozen=True)
    
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


class SuccessResponse(BaseModel):
    """Standard success response."""
    
    model_config = ConfigDict(frozen=True)
    
    message: str
    data: Optional[Dict[str, Any]] = None


class PaginationParams(BaseModel):
    """Pagination parameters."""
    
    limit: int = Field(default=100, ge=1, le=1000, description="Number of items to return")
    offset: int = Field(default=0, ge=0, description="Number of items to skip")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""
    
    items: List[T]
    total: int
    limit: int
    offset: int
    
    @property
    def has_next(self) -> bool:
        """Check if there are more items."""
        return (self.offset + self.limit) < self.total
    
    @property
    def has_previous(self) -> bool:
        """Check if there are previous items."""
        return self.offset > 0


class HealthResponse(BaseModel):
    """Health check response."""
    
    model_config = ConfigDict(frozen=True)
    
    status: str
    service: str
    version: str
    timestamp: str
    checks: Optional[Dict[str, str]] = None

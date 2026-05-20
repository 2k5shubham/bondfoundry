"""Common schemas used across API endpoints."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ErrorResponse(BaseModel):
    """Standard error response."""

    model_config = ConfigDict(frozen=True)

    error: str
    message: str
    details: dict[str, Any] | None = None


class SuccessResponse(BaseModel):
    """Standard success response."""

    model_config = ConfigDict(frozen=True)

    message: str
    data: dict[str, Any] | None = None


class PaginationParams(BaseModel):
    """Pagination parameters."""

    limit: int = Field(default=100, ge=1, le=1000, description="Number of items to return")
    offset: int = Field(default=0, ge=0, description="Number of items to skip")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""

    items: list[T]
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
    checks: dict[str, str] | None = None

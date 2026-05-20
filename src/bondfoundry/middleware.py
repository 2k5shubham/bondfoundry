"""FastAPI middleware for production features."""

import time
from typing import Callable, List, Optional
from uuid import uuid4

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .logging import get_correlation_id, get_logger, set_correlation_id

logger = get_logger(__name__)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Middleware to handle request correlation IDs."""

    HEADER_NAME = "X-Correlation-ID"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Extract or generate correlation ID and add to response."""
        # Get correlation ID from header or generate new one
        correlation_id = request.headers.get(self.HEADER_NAME)
        if not correlation_id:
            correlation_id = str(uuid4())

        # Set in context
        set_correlation_id(correlation_id)

        # Process request
        response = await call_next(request)

        # Add to response headers
        response.headers[self.HEADER_NAME] = correlation_id

        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log all requests."""

    def __init__(
        self,
        app: FastAPI,
        exclude_paths: Optional[List[str]] = None,
    ):
        super().__init__(app)
        self.exclude_paths = exclude_paths or ["/health", "/metrics"]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log request and response details."""
        # Skip logging for excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        start_time = time.perf_counter()

        # Log request
        logger.info(
            "Request started",
            extra={
                "method": request.method,
                "path": request.url.path,
                "query": str(request.query_params),
                "client_ip": request.client.host if request.client else None,
            },
        )

        # Process request
        try:
            response = await call_next(request)
        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.error(
                "Request failed with exception",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round(duration_ms, 2),
                    "error": str(e),
                },
            )
            raise

        # Calculate duration
        duration_ms = (time.perf_counter() - start_time) * 1000

        # Log response
        logger.info(
            "Request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
            },
        )

        # Add timing header
        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"

        return response


class APIKeyAuthMiddleware(BaseHTTPMiddleware):
    """Middleware for API key authentication."""

    HEADER_NAME = "X-API-Key"
    QUERY_PARAM = "api_key"

    def __init__(
        self,
        app: FastAPI,
        api_keys: Optional[List[str]] = None,
        exclude_paths: Optional[List[str]] = None,
        enabled: bool = True,
    ):
        super().__init__(app)
        self.api_keys = set(api_keys or [])
        self.exclude_paths = exclude_paths or [
            "/health",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/",
        ]
        self.enabled = enabled

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Validate API key."""
        # Skip if disabled
        if not self.enabled:
            return await call_next(request)

        # Skip excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        # Skip if no API keys configured
        if not self.api_keys:
            return await call_next(request)

        # Get API key from header or query param
        api_key = request.headers.get(self.HEADER_NAME)
        if not api_key:
            api_key = request.query_params.get(self.QUERY_PARAM)

        # Validate
        if not api_key:
            logger.warning(
                "Request missing API key",
                extra={
                    "path": request.url.path,
                    "client_ip": request.client.host if request.client else None,
                },
            )
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "API key required"},
            )

        if api_key not in self.api_keys:
            logger.warning(
                "Invalid API key",
                extra={
                    "path": request.url.path,
                    "client_ip": request.client.host if request.client else None,
                },
            )
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid API key"},
            )

        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiting middleware."""

    def __init__(
        self,
        app: FastAPI,
        requests_per_minute: int = 60,
        exclude_paths: Optional[List[str]] = None,
        enabled: bool = True,
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.exclude_paths = exclude_paths or ["/health", "/metrics"]
        self.enabled = enabled
        self._requests: dict = {}  # client_ip -> [(timestamp, count)]

    def _clean_old_requests(self, client_ip: str, current_time: float) -> None:
        """Remove requests older than 1 minute."""
        if client_ip not in self._requests:
            return
        cutoff = current_time - 60
        self._requests[client_ip] = [
            (ts, count)
            for ts, count in self._requests[client_ip]
            if ts > cutoff
        ]

    def _count_requests(self, client_ip: str) -> int:
        """Count requests in the last minute."""
        if client_ip not in self._requests:
            return 0
        return sum(count for _, count in self._requests[client_ip])

    def _add_request(self, client_ip: str, current_time: float) -> None:
        """Record a request."""
        if client_ip not in self._requests:
            self._requests[client_ip] = []
        self._requests[client_ip].append((current_time, 1))

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Apply rate limiting."""
        # Skip if disabled
        if not self.enabled:
            return await call_next(request)

        # Skip excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()

        # Clean old requests
        self._clean_old_requests(client_ip, current_time)

        # Check rate limit
        request_count = self._count_requests(client_ip)
        if request_count >= self.requests_per_minute:
            logger.warning(
                "Rate limit exceeded",
                extra={
                    "client_ip": client_ip,
                    "request_count": request_count,
                    "limit": self.requests_per_minute,
                },
            )
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Rate limit exceeded"},
                headers={
                    "Retry-After": "60",
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                },
            )

        # Record request
        self._add_request(client_ip, current_time)

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        remaining = self.requests_per_minute - self._count_requests(client_ip)
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))

        return response


def setup_middleware(
    app: FastAPI,
    *,
    api_keys: Optional[List[str]] = None,
    enable_auth: bool = False,
    enable_rate_limit: bool = False,
    rate_limit_rpm: int = 60,
) -> None:
    """Configure all production middleware.

    Args:
        app: FastAPI application
        api_keys: List of valid API keys (if auth enabled)
        enable_auth: Enable API key authentication
        enable_rate_limit: Enable rate limiting
        rate_limit_rpm: Requests per minute limit
    """
    # Order matters - correlation ID first
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    if enable_rate_limit:
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=rate_limit_rpm,
            enabled=True,
        )

    if enable_auth:
        app.add_middleware(
            APIKeyAuthMiddleware,
            api_keys=api_keys,
            enabled=True,
        )

"""FastAPI middleware for production features."""

import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .logging import get_logger, set_correlation_id

logger = get_logger(__name__)

# Type alias for middleware call_next function
RequestResponseEndpoint = Callable[[Request], Awaitable[Response]]


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Middleware to handle request correlation IDs."""

    HEADER_NAME = "X-Correlation-ID"

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Extract or generate correlation ID and add to response."""
        # Get correlation ID from header or generate new one
        correlation_id = request.headers.get(self.HEADER_NAME)
        if not correlation_id:
            correlation_id = str(uuid4())

        # Set in context
        set_correlation_id(correlation_id)

        # Process request
        response: Response = await call_next(request)

        # Add to response headers
        response.headers[self.HEADER_NAME] = correlation_id

        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log all requests."""

    def __init__(
        self,
        app: FastAPI,
        exclude_paths: list[str] | None = None,
    ):
        super().__init__(app)
        self.exclude_paths = exclude_paths or ["/health", "/metrics"]

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Log request and response details."""
        # Skip logging for excluded paths
        if request.url.path in self.exclude_paths:
            response: Response = await call_next(request)
            return response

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


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers to all responses."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Add security headers to response."""
        response: Response = await call_next(request)

        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # XSS protection (legacy but still useful)
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Referrer policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Permissions policy (restrict browser features)
        response.headers["Permissions-Policy"] = (
            "accelerometer=(), camera=(), geolocation=(), gyroscope=(), "
            "magnetometer=(), microphone=(), payment=(), usb=()"
        )

        # Content Security Policy (relaxed for API, stricter for docs pages)
        if request.url.path in ["/docs", "/redoc"]:
            # Allow inline scripts/styles for Swagger UI
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://cdn.jsdelivr.net"
            )
        else:
            response.headers["Content-Security-Policy"] = "default-src 'self'"

        return response


class APIKeyAuthMiddleware(BaseHTTPMiddleware):
    """Middleware for API key authentication.

    Security: Only accepts API keys via X-API-Key header.
    Query parameter authentication is disabled for security reasons
    (keys visible in logs, browser history, referrer headers).
    """

    HEADER_NAME = "X-API-Key"

    def __init__(
        self,
        app: FastAPI,
        api_keys: list[str] | None = None,
        exclude_paths: list[str] | None = None,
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
        self._failed_auth_count: dict[str, int] = {}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Validate API key."""
        # Skip if disabled
        if not self.enabled:
            response: Response = await call_next(request)
            return response

        # Skip excluded paths
        if request.url.path in self.exclude_paths:
            response = await call_next(request)
            return response

        # Skip if no API keys configured
        if not self.api_keys:
            response = await call_next(request)
            return response

        client_ip = request.client.host if request.client else "unknown"

        # Get API key from header only (query params disabled for security)
        api_key = request.headers.get(self.HEADER_NAME)

        # Validate
        if not api_key:
            self._log_auth_failure(client_ip, request.url.path, "missing")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "API key required. Use X-API-Key header."},
            )

        if api_key not in self.api_keys:
            self._log_auth_failure(client_ip, request.url.path, "invalid")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid API key"},
            )

        # Reset failed count on success
        self._failed_auth_count.pop(client_ip, None)

        return await call_next(request)

    def _log_auth_failure(self, client_ip: str, path: str, reason: str) -> None:
        """Log authentication failure with rate limiting on logs."""
        self._failed_auth_count[client_ip] = self._failed_auth_count.get(client_ip, 0) + 1
        count = self._failed_auth_count[client_ip]

        # Log first 3 failures, then every 10th to prevent log flooding
        if count <= 3 or count % 10 == 0:
            logger.warning(
                f"Auth failure ({reason})",
                extra={
                    "path": path,
                    "client_ip": client_ip,
                    "failure_count": count,
                },
            )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiting middleware."""

    def __init__(
        self,
        app: FastAPI,
        requests_per_minute: int = 60,
        exclude_paths: list[str] | None = None,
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

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Apply rate limiting."""
        # Skip if disabled
        if not self.enabled:
            response: Response = await call_next(request)
            return response

        # Skip excluded paths
        if request.url.path in self.exclude_paths:
            response = await call_next(request)
            return response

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
    api_keys: list[str] | None = None,
    enable_auth: bool = False,
    enable_rate_limit: bool = False,
    rate_limit_rpm: int = 60,
    enable_security_headers: bool = True,
) -> None:
    """Configure all production middleware.

    Args:
        app: FastAPI application
        api_keys: List of valid API keys (if auth enabled)
        enable_auth: Enable API key authentication
        enable_rate_limit: Enable rate limiting
        rate_limit_rpm: Requests per minute limit
        enable_security_headers: Enable security headers (default True)
    """
    # Order matters - security headers first, then correlation ID
    if enable_security_headers:
        app.add_middleware(SecurityHeadersMiddleware)

    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(RequestLoggingMiddleware)  # type: ignore[arg-type]

    if enable_rate_limit:
        app.add_middleware(
            RateLimitMiddleware,  # type: ignore[arg-type]
            requests_per_minute=rate_limit_rpm,
            enabled=True,
        )

    if enable_auth:
        app.add_middleware(
            APIKeyAuthMiddleware,  # type: ignore[arg-type]
            api_keys=api_keys,
            enabled=True,
        )

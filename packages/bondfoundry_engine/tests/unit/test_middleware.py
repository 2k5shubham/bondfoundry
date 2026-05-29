"""Unit tests for middleware components."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from starlette.requests import Request
from starlette.responses import Response

from bondfoundry.middleware import (
    CorrelationIdMiddleware,
    RequestLoggingMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)


class TestCorrelationIdMiddleware:
    """Test CorrelationIdMiddleware."""

    @pytest.fixture
    def app_with_correlation_id(self):
        """Create app with correlation ID middleware."""
        app = FastAPI()
        app.add_middleware(CorrelationIdMiddleware)

        @app.get("/test")
        async def test_endpoint():
            return {"message": "ok"}

        return app

    def test_generates_correlation_id_when_missing(self, app_with_correlation_id):
        """Test generates correlation ID when not provided."""
        client = TestClient(app_with_correlation_id)

        response = client.get("/test")

        assert response.status_code == 200
        assert "X-Correlation-ID" in response.headers
        assert len(response.headers["X-Correlation-ID"]) > 0

    def test_uses_provided_correlation_id(self, app_with_correlation_id):
        """Test uses correlation ID from request header."""
        client = TestClient(app_with_correlation_id)
        provided_id = "test-correlation-123"

        response = client.get("/test", headers={"X-Correlation-ID": provided_id})

        assert response.status_code == 200
        assert response.headers["X-Correlation-ID"] == provided_id


class TestSecurityHeadersMiddleware:
    """Test SecurityHeadersMiddleware."""

    @pytest.fixture
    def app_with_security_headers(self):
        """Create app with security headers middleware."""
        app = FastAPI()
        app.add_middleware(SecurityHeadersMiddleware)

        @app.get("/test")
        async def test_endpoint():
            return {"message": "ok"}

        @app.get("/docs")
        async def docs_endpoint():
            return {"message": "docs"}

        return app

    def test_adds_security_headers(self, app_with_security_headers):
        """Test adds all security headers to response."""
        client = TestClient(app_with_security_headers)

        response = client.get("/test")

        assert response.status_code == 200
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["X-XSS-Protection"] == "1; mode=block"
        assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "Permissions-Policy" in response.headers

    def test_csp_header_for_api_endpoints(self, app_with_security_headers):
        """Test CSP header for API endpoints."""
        client = TestClient(app_with_security_headers)

        response = client.get("/test")

        assert response.headers["Content-Security-Policy"] == "default-src 'self'"

    def test_relaxed_csp_for_docs(self, app_with_security_headers):
        """Test relaxed CSP for documentation pages."""
        client = TestClient(app_with_security_headers)

        response = client.get("/docs")

        csp = response.headers["Content-Security-Policy"]
        assert "unsafe-inline" in csp
        assert "cdn.jsdelivr.net" in csp


class TestRateLimitMiddleware:
    """Test RateLimitMiddleware."""

    @pytest.fixture
    def app_with_rate_limit(self):
        """Create app with rate limit middleware."""
        app = FastAPI()
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=5,
            enabled=True,
        )

        @app.get("/test")
        async def test_endpoint():
            return {"message": "ok"}

        @app.get("/health")
        async def health_endpoint():
            return {"status": "healthy"}

        return app

    def test_allows_requests_within_limit(self, app_with_rate_limit):
        """Test allows requests within rate limit."""
        client = TestClient(app_with_rate_limit)

        for _ in range(5):
            response = client.get("/test")
            assert response.status_code == 200

    def test_blocks_requests_exceeding_limit(self, app_with_rate_limit):
        """Test blocks requests exceeding rate limit."""
        client = TestClient(app_with_rate_limit)

        # Make requests up to limit
        for _ in range(5):
            client.get("/test")

        # This one should be blocked
        response = client.get("/test")

        assert response.status_code == 429
        assert "Rate limit exceeded" in response.json()["detail"]

    def test_adds_rate_limit_headers(self, app_with_rate_limit):
        """Test adds rate limit headers to response."""
        client = TestClient(app_with_rate_limit)

        response = client.get("/test")

        assert response.status_code == 200
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert response.headers["X-RateLimit-Limit"] == "5"

    def test_excludes_health_endpoint(self):
        """Test excludes the health endpoint from rate limiting.

        The middleware excludes its configured ``exclude_paths`` (default
        ``/healthz``, ``/metrics``); this test pins the contract by
        passing an explicit list so a future default change doesn't
        silently break the assertion.
        """
        app = FastAPI()
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=5,
            exclude_paths=["/health"],
            enabled=True,
        )

        @app.get("/health")
        async def health_endpoint():
            return {"status": "healthy"}

        client = TestClient(app)

        # Make many requests to health — none should be rate-limited.
        for _ in range(10):
            response = client.get("/health")
            assert response.status_code == 200

    def test_disabled_rate_limit_allows_all(self):
        """Test disabled rate limiting allows all requests."""
        app = FastAPI()
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=1,
            enabled=False,
        )

        @app.get("/test")
        async def test_endpoint():
            return {"message": "ok"}

        client = TestClient(app)

        for _ in range(10):
            response = client.get("/test")
            assert response.status_code == 200


class TestRequestLoggingMiddleware:
    """Test RequestLoggingMiddleware."""

    @pytest.fixture
    def app_with_logging(self):
        """Create app with logging middleware."""
        app = FastAPI()
        app.add_middleware(RequestLoggingMiddleware)

        @app.get("/test")
        async def test_endpoint():
            return {"message": "ok"}

        @app.get("/health")
        async def health_endpoint():
            return {"status": "healthy"}

        return app

    def test_adds_response_time_header(self, app_with_logging):
        """Test adds X-Response-Time header."""
        client = TestClient(app_with_logging)

        response = client.get("/test")

        assert response.status_code == 200
        assert "X-Response-Time" in response.headers
        assert "ms" in response.headers["X-Response-Time"]

    def test_excludes_health_from_logging(self, app_with_logging):
        """Test excludes health endpoint from detailed logging."""
        client = TestClient(app_with_logging)

        response = client.get("/health")

        # Should still work but won't add timing header for excluded paths
        assert response.status_code == 200

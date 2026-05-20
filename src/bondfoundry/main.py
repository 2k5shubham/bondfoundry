"""FastAPI application entry point."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routers import curves, instruments, positions, pricing, reports, trades
from .config import get_settings
from .logging import get_logger, setup_logging
from .metrics import setup_metrics
from .middleware import setup_middleware
from .schemas.common import HealthResponse

logger = get_logger(__name__)

# OpenAPI tags metadata
TAGS_METADATA = [
    {
        "name": "instruments",
        "description": "Bond instrument reference data management. Create, update, and query bond definitions including ISIN, coupon, maturity, and day count conventions.",
    },
    {
        "name": "trades",
        "description": "Trade ingestion and history. Book trades via REST or CSV upload, query trade history by portfolio or instrument.",
    },
    {
        "name": "positions",
        "description": "Portfolio position queries. View aggregated positions by portfolio, instrument, or date.",
    },
    {
        "name": "curves",
        "description": "Yield curve management. Ingest curves from providers (ECB, mock, CSV), query by currency and date, interpolate rates.",
    },
    {
        "name": "pricing",
        "description": "Bond pricing and risk calculations. Calculate clean/dirty prices, YTM, DV01, duration, convexity, and run scenario analysis.",
    },
    {
        "name": "reports",
        "description": "EOD valuations and scenario reports. Run portfolio valuations, scenario analysis, and retrieve historical reports.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    settings = get_settings()

    # Setup logging
    setup_logging(
        level=settings.log_level,
        json_format=settings.log_json,
        service_name="bondfoundry-api",
    )

    logger.info(
        "Starting BondFoundry API",
        extra={
            "environment": settings.environment,
            "version": "0.1.0",
        },
    )

    yield

    logger.info("Shutting down BondFoundry API")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()

    # Determine auth description
    auth_desc = (
        "API key authentication enabled. Include `X-API-Key` header."
        if settings.auth_enabled
        else "No authentication required (development mode)."
    )

    # Disable docs in production if configured
    docs_url = None if (settings.is_production and settings.disable_docs_in_production) else "/docs"
    redoc_url = None if (settings.is_production and settings.disable_docs_in_production) else "/redoc"

    app = FastAPI(
        title="BondFoundry API",
        description=f"""
## Open-source fixed-income post-trade and risk platform

BondFoundry provides a complete API for:

- **Instrument Management** - Bond reference data with support for various coupon frequencies and day count conventions
- **Trade Ingestion** - Book trades via REST API or CSV upload
- **Position Tracking** - Real-time portfolio position aggregation
- **Market Data** - Yield curve management with multiple provider integrations
- **Pricing** - Clean/dirty price calculations using discounted cashflow methodology
- **Risk Analytics** - DV01, modified duration, convexity, and scenario analysis
- **Reporting** - End-of-day valuations and scenario reports

### Quick Start

1. Create an instrument: `POST /api/v1/instruments/`
2. Ingest a yield curve: `POST /api/v1/curves/ingest`
3. Price the bond: `POST /api/v1/pricing/price`
4. Calculate risk: `POST /api/v1/pricing/risk`

### Authentication

{auth_desc}

### Observability

- Health check: `GET /health`
- Metrics (Prometheus): `GET /metrics`
        """,
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_tags=TAGS_METADATA,
        contact={
            "name": "BondFoundry",
            "url": "https://github.com/bondfoundry/bondfoundry",
        },
        license_info={
            "name": "MIT",
            "url": "https://opensource.org/licenses/MIT",
        },
        lifespan=lifespan,
    )

    # CORS middleware - secure configuration
    # Don't allow credentials with wildcard origins (CORS spec violation)
    allow_credentials = settings.cors_origins != "*"
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=allow_credentials,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Correlation-ID"],
    )

    # Production middleware (logging, auth, rate limiting)
    setup_middleware(
        app,
        api_keys=settings.api_key_list,
        enable_auth=settings.auth_enabled,
        enable_rate_limit=settings.rate_limit_enabled,
        rate_limit_rpm=settings.rate_limit_rpm,
    )

    # Metrics
    if settings.metrics_enabled:
        setup_metrics(app)

    # Include routers
    app.include_router(instruments.router, prefix="/api/v1")
    app.include_router(trades.router, prefix="/api/v1")
    app.include_router(positions.router, prefix="/api/v1")
    app.include_router(curves.router, prefix="/api/v1")
    app.include_router(pricing.router, prefix="/api/v1")
    app.include_router(reports.router, prefix="/api/v1")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    async def health_check() -> HealthResponse:
        """Health check endpoint.

        Returns service status and dependency health.
        In production, error details are hidden for security.
        """
        checks: dict[str, str] = {}

        # Database check
        try:
            from sqlalchemy import text

            from .database import database

            async with database.get_engine().connect() as conn:
                await conn.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception as e:
            # Log full error server-side, return generic message to client
            logger.error(f"Database health check failed: {e}")
            checks["database"] = "error" if settings.is_production else f"error: {str(e)[:50]}"

        # Redis check
        try:
            import redis

            r = redis.from_url(settings.redis_url)
            r.ping()
            checks["redis"] = "ok"
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            checks["redis"] = "error" if settings.is_production else f"error: {str(e)[:50]}"

        # Determine overall status
        all_ok = all(v == "ok" for v in checks.values())
        health_status = "healthy" if all_ok else "degraded"

        return HealthResponse(
            status=health_status,
            service="bondfoundry-api",
            version="0.1.0",
            timestamp=datetime.now(UTC).isoformat(),
            checks=checks,
        )

    @app.get("/", tags=["health"])
    async def root() -> dict[str, Any]:
        """Root endpoint."""
        return {
            "message": "Welcome to BondFoundry API",
            "version": "0.1.0",
            "environment": settings.environment,
            "docs": "/docs",
            "health": "/health",
            "metrics": "/metrics" if settings.metrics_enabled else None,
        }

    return app


app = create_app()

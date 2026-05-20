"""FastAPI application entry point."""

from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .api.routers import instruments, trades, positions
from .schemas.common import HealthResponse


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title="BondFoundry",
        description="Open-source fixed-income post-trade and risk platform",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Include routers
    app.include_router(instruments.router, prefix="/api/v1")
    app.include_router(trades.router, prefix="/api/v1") 
    app.include_router(positions.router, prefix="/api/v1")

    @app.get("/health", response_model=HealthResponse)
    async def health_check() -> HealthResponse:
        """Health check endpoint."""
        return HealthResponse(
            status="healthy",
            service="bondfoundry-api",
            version="0.1.0",
            timestamp=datetime.utcnow().isoformat(),
            checks={
                "database": "ok",  # Would check actual DB connection
                "redis": "ok",     # Would check actual Redis connection
            }
        )

    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "message": "Welcome to BondFoundry API",
            "docs": "/docs",
            "health": "/health"
        }

    return app


app = create_app()

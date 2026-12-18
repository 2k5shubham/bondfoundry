"""FastAPI auth dependencies for the engine REST + MCP layers."""

from .deps import (
    ActorDep,
    AuthenticatedActor,
    PortfolioDep,
    TenantDep,
    authorize_portfolio,
    require_portfolio,
)

__all__ = [
    "ActorDep",
    "AuthenticatedActor",
    "PortfolioDep",
    "TenantDep",
    "authorize_portfolio",
    "require_portfolio",
]

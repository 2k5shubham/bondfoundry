"""FastAPI dependencies that turn the authlib-resolved actor into an Actor row.

`bondfoundry_authlib.install_auth_middleware` lands an ``actor_id`` on
``request.state``. This module looks the row up in Postgres, auto-
provisions LLM and engine actors on first contact, validates the
tenant scope coming from ``X-Tenant-Id``, and resolves the portfolio
role for the requested portfolio.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..models import Actor, ActorKind, ActorPortfolioAccess, Portfolio, PortfolioRole, Tenant


@dataclass(frozen=True)
class AuthenticatedActor:
    """Caller identity resolved into the Actor row + tenant."""

    actor: Actor
    tenant_id: str

    @property
    def id(self) -> str:
        return self.actor.id

    @property
    def kind(self) -> ActorKind:
        return self.actor.kind


def _derive_kind(actor_id: str) -> ActorKind:
    head = actor_id.split(":", 1)[0]
    try:
        return ActorKind(head)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                f"actor_id {actor_id!r} has no recognised kind prefix; "
                "expected human:* / llm:* / engine:*"
            ),
        ) from exc


async def _ensure_actor(
    session: AsyncSession, actor_id: str, tenant_id: str
) -> Actor:
    """Auto-provision missing actors (LLM sessions, engine workers)."""
    result = await session.execute(select(Actor).where(Actor.id == actor_id))
    actor = result.scalar_one_or_none()
    if actor is not None:
        actor.last_seen_at = datetime.now(tz=timezone.utc)
        await session.flush()
        return actor
    actor = Actor(
        id=actor_id,
        kind=_derive_kind(actor_id),
        display_name=actor_id,
        tenant_id=tenant_id,
        last_seen_at=datetime.now(tz=timezone.utc),
    )
    session.add(actor)
    await session.flush()
    return actor


async def get_actor(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    x_tenant_id: Annotated[str | None, Header(alias="X-Tenant-Id")] = None,
) -> AuthenticatedActor:
    """Resolve the authenticated actor + tenant for this request.

    Tenant resolution order:

    1. ``X-Tenant-Id`` header (preferred — explicit at the transport)
    2. The actor's existing ``tenant_id`` (when the row pre-exists)
    3. ``BONDFOUNDRY_DEMO_TENANT`` (dev fallback)
    """
    actor_id = getattr(request.state, "actor_id", None)
    if not actor_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthenticated"
        )

    # First-pass: lookup an existing row to learn its tenant.
    existing = (
        await session.execute(select(Actor).where(Actor.id == actor_id))
    ).scalar_one_or_none()

    tenant_id = (
        x_tenant_id
        or (existing.tenant_id if existing else None)
        or os.environ.get("BONDFOUNDRY_DEMO_TENANT", "demo")
    )

    # Validate the tenant exists.
    tenant_row = (
        await session.execute(select(Tenant.id).where(Tenant.id == tenant_id))
    ).scalar_one_or_none()
    if tenant_row is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"unknown tenant {tenant_id!r}",
        )

    # If the actor already exists in a different tenant, refuse.
    if existing is not None and existing.tenant_id != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="cross-tenant access denied",
        )

    actor = existing or await _ensure_actor(session, actor_id, tenant_id)
    return AuthenticatedActor(actor=actor, tenant_id=tenant_id)


ActorDep = Annotated[AuthenticatedActor, Depends(get_actor)]


async def get_tenant_id(actor: ActorDep) -> str:
    return actor.tenant_id


TenantDep = Annotated[str, Depends(get_tenant_id)]


async def get_portfolio_role(
    actor: ActorDep,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    portfolio: Annotated[str | None, Query(description="portfolio id")] = None,
) -> tuple[str | None, str | None]:
    """Return (portfolio_id, role) for the request.

    ``role`` is None when no portfolio is requested (read-only listings).
    """
    if not portfolio:
        return None, None

    pf = (
        await session.execute(
            select(Portfolio).where(
                Portfolio.id == portfolio, Portfolio.tenant_id == actor.tenant_id
            )
        )
    ).scalar_one_or_none()
    if pf is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="portfolio not found"
        )

    access = (
        await session.execute(
            select(ActorPortfolioAccess).where(
                ActorPortfolioAccess.actor_id == actor.id,
                ActorPortfolioAccess.portfolio_id == pf.id,
            )
        )
    ).scalar_one_or_none()
    if access is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"actor lacks access to portfolio {pf.id!r}",
        )
    return pf.id, access.role.value


PortfolioDep = Annotated[tuple[str | None, str | None], Depends(get_portfolio_role)]


def require_portfolio(min_role: PortfolioRole) -> object:
    """Build a FastAPI dependency that requires ``min_role`` on the portfolio."""
    rank = {"viewer": 0, "trader": 1, "manager": 2}

    async def _dep(portfolio: PortfolioDep) -> tuple[str, str]:
        pid, role = portfolio
        if pid is None or role is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="portfolio query param required",
            )
        if rank[role] < rank[min_role.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"role {role} insufficient (need {min_role.value} or higher)",
            )
        return pid, role

    return Depends(_dep)

"""FastAPI dependencies that turn the authlib-resolved actor into an Actor row.

`bondfoundry_authlib.install_auth_middleware` lands an ``actor_id`` (and,
for OIDC, a verified ``tenant_id``) on ``request.state``. This module
looks the row up in Postgres, resolves the tenant, and resolves the
portfolio role for the requested portfolio.

Tenant binding (ADR 004, issue #61):

- ``human:*`` actors get their tenant from the verified OIDC tenant claim
  (``BONDFOUNDRY_OIDC_TENANT_CLAIM``) or from their existing actor row.
  An unknown human with neither is provisioned only into
  ``BONDFOUNDRY_HUMAN_DEFAULT_TENANT`` when an operator has set it, and
  is refused otherwise. ``X-Tenant-Id`` never chooses a human's tenant;
  when sent it must match, or the request gets 403.
- ``llm:*`` and ``engine:*`` actors keep the earlier behaviour: tenant
  from ``X-Tenant-Id``, then the existing row, then
  ``BONDFOUNDRY_DEMO_TENANT``, with auto-provisioning on first contact.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, datetime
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


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def _resolve_human_tenant(actor_id: str, existing: Actor | None, claim_tenant: str | None) -> str:
    """Pick a human actor's tenant without consulting the client.

    Sources, in order: the existing actor row, the verified tenant claim,
    then ``BONDFOUNDRY_HUMAN_DEFAULT_TENANT``. A claim that disagrees with
    the row is refused rather than silently moving the actor.
    """
    if existing is not None:
        if claim_tenant is not None and claim_tenant != existing.tenant_id:
            raise _forbidden("tenant claim does not match the actor's tenant")
        return existing.tenant_id
    if claim_tenant is not None:
        return claim_tenant
    default_tenant = os.environ.get("BONDFOUNDRY_HUMAN_DEFAULT_TENANT", "").strip()
    if default_tenant:
        return default_tenant
    raise _forbidden(
        f"human actor {actor_id!r} is not provisioned: no tenant claim, no actor row "
        "and no BONDFOUNDRY_HUMAN_DEFAULT_TENANT"
    )


async def _provision_actor(session: AsyncSession, actor_id: str, tenant_id: str) -> Actor:
    """Create the actor row on first contact. ``tenant_id`` is already resolved."""
    actor = Actor(
        id=actor_id,
        kind=_derive_kind(actor_id),
        display_name=actor_id,
        tenant_id=tenant_id,
        last_seen_at=datetime.now(tz=UTC),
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

    Humans: tenant from the existing row, the verified tenant claim on
    ``request.state.tenant_id``, or ``BONDFOUNDRY_HUMAN_DEFAULT_TENANT``,
    in that order; refused when none applies.

    LLM and engine actors: ``X-Tenant-Id``, then the existing row, then
    ``BONDFOUNDRY_DEMO_TENANT``; auto-provisioned on first contact.

    For every kind, a sent ``X-Tenant-Id`` that differs from the resolved
    tenant gets 403.
    """
    actor_id = getattr(request.state, "actor_id", None)
    if not actor_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthenticated")

    existing = (
        await session.execute(select(Actor).where(Actor.id == actor_id))
    ).scalar_one_or_none()
    kind = existing.kind if existing is not None else _derive_kind(actor_id)

    if kind is ActorKind.HUMAN:
        claim_tenant: str | None = getattr(request.state, "tenant_id", None)
        tenant_id = _resolve_human_tenant(actor_id, existing, claim_tenant)
    else:
        tenant_id = (
            x_tenant_id
            or (existing.tenant_id if existing else None)
            or os.environ.get("BONDFOUNDRY_DEMO_TENANT", "demo")
        )

    # For humans the header is only a consistency check. For every kind an
    # existing row pins the tenant.
    if x_tenant_id and x_tenant_id != tenant_id:
        raise _forbidden("cross-tenant access denied")
    if existing is not None and existing.tenant_id != tenant_id:
        raise _forbidden("cross-tenant access denied")

    # Validate the tenant exists.
    tenant_row = (
        await session.execute(select(Tenant.id).where(Tenant.id == tenant_id))
    ).scalar_one_or_none()
    if tenant_row is None:
        raise _forbidden(f"unknown tenant {tenant_id!r}")

    actor = existing or await _provision_actor(session, actor_id, tenant_id)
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="portfolio not found")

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

_ROLE_RANK = {"viewer": 0, "trader": 1, "manager": 2}


async def authorize_portfolio(
    session: AsyncSession,
    actor: AuthenticatedActor,
    portfolio_id: str,
    min_role: PortfolioRole,
) -> PortfolioRole:
    """Check ``actor`` holds at least ``min_role`` on ``portfolio_id`` and return the role.

    For a portfolio id that arrives in a path or body rather than the
    ``portfolio`` query parameter. A portfolio outside the actor's tenant
    gets 404, the same as one that does not exist; no grant or a lower
    role gets 403.
    """
    pf_id = (
        await session.execute(
            select(Portfolio.id).where(
                Portfolio.id == portfolio_id, Portfolio.tenant_id == actor.tenant_id
            )
        )
    ).scalar_one_or_none()
    if pf_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Portfolio {portfolio_id} not found"
        )
    role = (
        await session.execute(
            select(ActorPortfolioAccess.role).where(
                ActorPortfolioAccess.actor_id == actor.id,
                ActorPortfolioAccess.portfolio_id == pf_id,
            )
        )
    ).scalar_one_or_none()
    if role is None:
        raise _forbidden(f"actor lacks access to portfolio {pf_id!r}")
    if _ROLE_RANK[role.value] < _ROLE_RANK[min_role.value]:
        raise _forbidden(f"role {role.value} insufficient (need {min_role.value} or higher)")
    return role


def require_portfolio(min_role: PortfolioRole) -> object:
    """Build a FastAPI dependency that requires ``min_role`` on the portfolio."""

    async def _dep(portfolio: PortfolioDep) -> tuple[str, str]:
        pid, role = portfolio
        if pid is None or role is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="portfolio query param required",
            )
        if _ROLE_RANK[role] < _ROLE_RANK[min_role.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"role {role} insufficient (need {min_role.value} or higher)",
            )
        return pid, role

    return Depends(_dep)

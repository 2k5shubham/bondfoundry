"""Seed the demo tenant + portfolio + demo user.

Idempotent. Called from ``make demo`` and the docker-compose
``bondfoundry-engine`` entrypoint when ``BONDFOUNDRY_ENV=dev``.
"""

from __future__ import annotations

import asyncio
import logging
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from bondfoundry.database import database
from bondfoundry.models import (
    Actor,
    ActorKind,
    ActorPortfolioAccess,
    Portfolio,
    PortfolioRole,
    Tenant,
)

logger = logging.getLogger("bondfoundry.scripts.seed")


async def _seed() -> None:
    engine = database.get_engine()
    Session = async_sessionmaker(engine, expire_on_commit=False)

    tenant_id = os.environ.get("BONDFOUNDRY_DEMO_TENANT", "demo")
    actor_id = os.environ.get("BONDFOUNDRY_DEMO_HUMAN_ACTOR", "human:demo-user")
    portfolio_id = f"{tenant_id}:treasury"

    async with Session() as session:
        async with session.begin():
            tenant = (
                await session.execute(select(Tenant).where(Tenant.id == tenant_id))
            ).scalar_one_or_none()
            if tenant is None:
                session.add(Tenant(id=tenant_id, name=f"{tenant_id.title()} Tenant"))

            actor = (
                await session.execute(select(Actor).where(Actor.id == actor_id))
            ).scalar_one_or_none()
            if actor is None:
                session.add(
                    Actor(
                        id=actor_id,
                        kind=ActorKind.HUMAN,
                        display_name="Demo User",
                        tenant_id=tenant_id,
                    )
                )

            portfolio = (
                await session.execute(
                    select(Portfolio).where(Portfolio.id == portfolio_id)
                )
            ).scalar_one_or_none()
            if portfolio is None:
                session.add(
                    Portfolio(
                        id=portfolio_id,
                        tenant_id=tenant_id,
                        name="Demo Treasury Book",
                        base_ccy="USD",
                    )
                )

            access = (
                await session.execute(
                    select(ActorPortfolioAccess).where(
                        ActorPortfolioAccess.actor_id == actor_id,
                        ActorPortfolioAccess.portfolio_id == portfolio_id,
                    )
                )
            ).scalar_one_or_none()
            if access is None:
                session.add(
                    ActorPortfolioAccess(
                        actor_id=actor_id,
                        portfolio_id=portfolio_id,
                        role=PortfolioRole.MANAGER,
                    )
                )

    logger.info(
        "Seeded demo data",
        extra={"tenant": tenant_id, "actor": actor_id, "portfolio": portfolio_id},
    )


def main() -> None:
    """Console-script entry point for ``bondfoundry-seed``."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    asyncio.run(_seed())


if __name__ == "__main__":
    main()

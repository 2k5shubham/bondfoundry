"""Read-only MCP resources — ``bondfoundry://...`` URIs.

Resources are cheaper than tools for read-only context: they don't
trigger a tool-use → tool-result round-trip and don't write audit
rows. The agent's skill calls ``recon://status`` (or equivalent here)
at the start of every session to orient on the current state.
"""

from __future__ import annotations

import json
import logging
from datetime import date

from bondfoundry_policy import PolicyConfig
from mcp.server.fastmcp import FastMCP
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from ..database import database
from ..models import (
    Actor,
    ActorPortfolioAccess,
    AuditEvent,
    Curve,
    Instrument,
    Portfolio,
    Position,
    Report,
    Trade,
)
from .auth import actor_id_var, tenant_id_var

logger = logging.getLogger("bondfoundry.mcp_server.resources")


def register_resources(mcp: FastMCP, config: PolicyConfig) -> None:
    """Register all bondfoundry:// resources."""

    Session = async_sessionmaker(database.get_engine(), expire_on_commit=False)

    @mcp.resource("bondfoundry://status")
    async def status() -> str:
        """KPI snapshot for the active tenant."""
        async with Session() as session:
            tenant_id = tenant_id_var.get()
            instr_count = (await session.execute(select(Instrument))).scalars().all()
            portfolios = (
                (await session.execute(select(Portfolio).where(Portfolio.tenant_id == tenant_id)))
                .scalars()
                .all()
            )
            trade_rows = (
                (await session.execute(select(Trade).where(Trade.tenant_id == tenant_id)))
                .scalars()
                .all()
            )
            return json.dumps(
                {
                    "tenant_id": tenant_id,
                    "instruments": len(instr_count),
                    "portfolios": [{"id": p.id, "base_ccy": p.base_ccy} for p in portfolios],
                    "trade_count": len(trade_rows),
                },
                indent=2,
            )

    @mcp.resource("bondfoundry://policy")
    async def policy() -> str:
        """The current ``PolicyConfig`` (clauses + thresholds + overrides)."""
        return json.dumps(
            {
                "materiality_usd": str(config.materiality_usd),
                "require_rationale_above_usd": str(config.require_rationale_above_usd),
                "llm_blocked_tools": sorted(config.llm_blocked_tools),
                "portfolio_materiality_overrides": {
                    k: str(v) for k, v in config.portfolio_materiality_overrides.items()
                },
                "portfolio_rationale_overrides": {
                    k: str(v) for k, v in config.portfolio_rationale_overrides.items()
                },
                "portfolio_llm_blocked_tools": {
                    k: sorted(v) for k, v in config.portfolio_llm_blocked_tools.items()
                },
                "clauses": {
                    r.value: {
                        "rule_text": clause.rule_text,
                        "rule_source": clause.rule_source,
                    }
                    for r, clause in config.clauses.items()
                },
            },
            indent=2,
        )

    @mcp.resource("bondfoundry://instruments")
    async def instruments() -> str:
        async with Session() as session:
            rows = (await session.execute(select(Instrument).limit(200))).scalars().all()
            return json.dumps(
                [
                    {
                        "isin": i.isin,
                        "issuer": i.issuer,
                        "currency": i.currency,
                        "coupon": str(i.coupon),
                        "maturity_date": i.maturity_date.isoformat(),
                    }
                    for i in rows
                ],
                indent=2,
            )

    @mcp.resource("bondfoundry://portfolios")
    async def portfolios() -> str:
        async with Session() as session:
            actor_id = actor_id_var.get()
            tenant_id = tenant_id_var.get()
            # The agent gets the portfolios its actor can see.
            grants = (
                await session.execute(
                    select(ActorPortfolioAccess, Portfolio)
                    .join(Portfolio, Portfolio.id == ActorPortfolioAccess.portfolio_id)
                    .where(
                        ActorPortfolioAccess.actor_id == actor_id,
                        Portfolio.tenant_id == tenant_id,
                    )
                )
            ).all()
            return json.dumps(
                [
                    {
                        "id": pf.id,
                        "name": pf.name,
                        "base_ccy": pf.base_ccy,
                        "role": grant.role.value,
                    }
                    for grant, pf in grants
                ],
                indent=2,
            )

    @mcp.resource("bondfoundry://positions/{portfolio_id}")
    async def positions(portfolio_id: str) -> str:
        async with Session() as session:
            tenant_id = tenant_id_var.get()
            rows = (
                (
                    await session.execute(
                        select(Position).where(
                            Position.tenant_id == tenant_id,
                            Position.portfolio_id == portfolio_id,
                        )
                    )
                )
                .scalars()
                .all()
            )
            return json.dumps(
                [
                    {
                        "isin": p.isin,
                        "quantity": str(p.quantity),
                        "as_of": p.as_of.isoformat(),
                    }
                    for p in rows
                ],
                indent=2,
            )

    @mcp.resource("bondfoundry://curves/latest/{currency}")
    async def latest_curve(currency: str) -> str:
        async with Session() as session:
            rows = (
                (
                    await session.execute(
                        select(Curve)
                        .where(Curve.currency == currency)
                        .order_by(Curve.date.desc())
                        .limit(1)
                    )
                )
                .scalars()
                .all()
            )
            if not rows:
                return json.dumps({"detail": "no curve"})
            curve = rows[0]
            return json.dumps(
                {
                    "id": curve.id,
                    "currency": curve.currency,
                    "date": curve.date.isoformat(),
                    "type": curve.type.value,
                    "points": [{"term": str(p.term), "rate": str(p.rate)} for p in curve.points],
                },
                indent=2,
            )

    @mcp.resource("bondfoundry://trades/{portfolio_id}")
    async def trades(portfolio_id: str) -> str:
        async with Session() as session:
            tenant_id = tenant_id_var.get()
            rows = (
                (
                    await session.execute(
                        select(Trade)
                        .where(
                            Trade.tenant_id == tenant_id,
                            Trade.portfolio_id == portfolio_id,
                        )
                        .order_by(Trade.trade_date.desc())
                        .limit(100)
                    )
                )
                .scalars()
                .all()
            )
            return json.dumps(
                [
                    {
                        "id": t.id,
                        "isin": t.isin,
                        "side": t.side.value,
                        "quantity": str(t.quantity),
                        "price": str(t.price),
                        "trade_date": t.trade_date.isoformat(),
                    }
                    for t in rows
                ],
                indent=2,
            )

    @mcp.resource("bondfoundry://reports/{portfolio_id}/{as_of}")
    async def report(portfolio_id: str, as_of: str) -> str:
        async with Session() as session:
            tenant_id = tenant_id_var.get()
            row = (
                await session.execute(
                    select(Report).where(
                        Report.tenant_id == tenant_id,
                        Report.portfolio_id == portfolio_id,
                        Report.as_of == date.fromisoformat(as_of),
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                return json.dumps({"detail": "report not found"})
            return json.dumps(
                {
                    "id": row.id,
                    "portfolio_id": row.portfolio_id,
                    "as_of": row.as_of.isoformat(),
                    "type": row.type.value,
                    "status": row.status.value,
                    "payload": row.payload,
                },
                indent=2,
            )

    @mcp.resource("bondfoundry://audit")
    async def audit() -> str:
        async with Session() as session:
            tenant_id = tenant_id_var.get()
            rows = (
                (
                    await session.execute(
                        select(AuditEvent)
                        .where(AuditEvent.tenant_id == tenant_id)
                        .order_by(AuditEvent.ts.desc())
                        .limit(50)
                    )
                )
                .scalars()
                .all()
            )
            return json.dumps(
                [
                    {
                        "id": r.id,
                        "ts": r.ts.isoformat(),
                        "actor_id": r.actor_id,
                        "tool": r.tool,
                        "tier": r.tier,
                        "event_type": r.event_type.value,
                        "portfolio_id": r.portfolio_id,
                        "rule_text": r.rule_text,
                        "rule_source": r.rule_source,
                    }
                    for r in rows
                ],
                indent=2,
            )

    @mcp.resource("bondfoundry://actors")
    async def actors() -> str:
        async with Session() as session:
            tenant_id = tenant_id_var.get()
            rows = (
                (await session.execute(select(Actor).where(Actor.tenant_id == tenant_id)))
                .scalars()
                .all()
            )
            return json.dumps(
                [
                    {
                        "id": a.id,
                        "kind": a.kind.value,
                        "display_name": a.display_name,
                    }
                    for a in rows
                ],
                indent=2,
            )


__all__ = ["register_resources"]

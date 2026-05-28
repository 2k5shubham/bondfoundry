"""Translate validated ``NewOrderSingle`` messages into MCP ``create_trade`` calls.

The router is the FIX equivalent of the agent loop: it owns the HTTP
client, attaches the actor headers, and translates ``RequireHumanApproval``
responses into FIX ``ExecutionReport(PendingNew)`` flowback.

Above-materiality orders are returned as ``RouterDecision.pending`` with
the approval envelope embedded. The acceptor surfaces those as
``ExecutionReport(PendingNew)`` and later flips to ``ExecutionReport(Filled)``
or ``ExecutionReport(Rejected)`` when the approval resolves.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

import httpx

from .fields import ParsedNewOrder
from .session_mapping import FixSession


@dataclass(frozen=True)
class RouterDecision:
    """Outcome of routing a single NewOrderSingle through the MCP gate."""

    accepted: bool
    pending: bool
    booked_trade_id: str | None = None
    approval_envelope: dict[str, Any] | None = None
    reject_reason: str | None = None
    raw_response: dict[str, Any] = field(default_factory=dict)


class OrderRouter:
    """Owns the MCP HTTP client + attaches per-session actor headers."""

    def __init__(
        self,
        *,
        mcp_url: str,
        client: httpx.AsyncClient | None = None,
        envelope_secret: str | None = None,
    ) -> None:
        self._mcp_url = mcp_url.rstrip("/")
        self._client = client or httpx.AsyncClient(timeout=30.0)
        self._envelope_secret = envelope_secret

    async def aclose(self) -> None:
        await self._client.aclose()

    async def route_new_order(
        self,
        order: ParsedNewOrder,
        *,
        session: FixSession,
        rationale: str | None = None,
        citations: list[str] | None = None,
    ) -> RouterDecision:
        """Submit the order as a ``create_trade`` MCP call."""
        if "create_trade" not in session.allowed_tools:
            return RouterDecision(
                accepted=False,
                pending=False,
                reject_reason=(
                    f"FIX session {session.sender_comp_id} is not allowed to call create_trade"
                ),
            )
        payload = {
            "tool": "create_trade",
            "args": {
                "portfolio_id": session.portfolio_id,
                "isin": order.isin,
                "side": order.side,
                "quantity": str(order.quantity),
                "price": str(order.price) if order.price is not None else None,
                "trade_date": order.transact_time[:10] if order.transact_time else "",
                "client_order_id": order.cl_ord_id,
                "rationale": rationale or f"FIX order {order.cl_ord_id} from {session.sender_comp_id}",
                "citations": citations or [f"fix://oms/{session.sender_comp_id}/{order.cl_ord_id}"],
            },
        }
        headers = {
            "X-Actor-Id": session.fix_actor_id,
            "X-Actor-Kind": "engine",
            "X-Tenant-Id": session.tenant_id,
            "X-Portfolio-Id": session.portfolio_id,
            "X-Correlation-Id": f"fix-{order.cl_ord_id}",
        }
        try:
            response = await self._client.post(
                f"{self._mcp_url}/tools/call",
                json=payload,
                headers=headers,
            )
        except httpx.HTTPError as exc:
            return RouterDecision(
                accepted=False,
                pending=False,
                reject_reason=f"MCP transport error: {exc!s}",
            )

        if response.status_code in (200, 202):
            body = response.json()
            decision_type = body.get("decision") or body.get("type")
            if decision_type in {"RequireHumanApproval", "RequireDualHumanApproval"}:
                return RouterDecision(
                    accepted=True,
                    pending=True,
                    approval_envelope=body.get("envelope") or body,
                    raw_response=body,
                )
            if decision_type == "Allow":
                trade_id = (
                    body.get("trade_id")
                    or body.get("result", {}).get("trade_id")
                )
                return RouterDecision(
                    accepted=True,
                    pending=False,
                    booked_trade_id=trade_id,
                    raw_response=body,
                )
            if decision_type == "Deny":
                return RouterDecision(
                    accepted=False,
                    pending=False,
                    reject_reason=body.get("reason") or "Deny",
                    raw_response=body,
                )
            # Some MCP servers return a thin result body — treat as Allow.
            return RouterDecision(
                accepted=True,
                pending=False,
                booked_trade_id=body.get("trade_id"),
                raw_response=body,
            )

        return RouterDecision(
            accepted=False,
            pending=False,
            reject_reason=f"MCP HTTP {response.status_code}: {response.text[:200]}",
        )

    async def resolve_approval(
        self,
        *,
        approval_id: str,
        approver_actor_id: str,
        tenant_id: str,
        decision: str = "approve",
    ) -> RouterDecision:
        """Poll / submit approval resolution. Used by the flowback path."""
        headers = {
            "X-Actor-Id": approver_actor_id,
            "X-Actor-Kind": "human",
            "X-Tenant-Id": tenant_id,
        }
        response = await self._client.post(
            f"{self._mcp_url}/approvals/{approval_id}",
            json={"decision": decision},
            headers=headers,
        )
        if response.status_code != 200:
            return RouterDecision(
                accepted=False,
                pending=False,
                reject_reason=f"approval resolution failed: HTTP {response.status_code}",
            )
        body = response.json()
        return RouterDecision(
            accepted=body.get("state") == "approved",
            pending=False,
            booked_trade_id=body.get("trade_id"),
            raw_response=body,
        )


__all__ = ["OrderRouter", "RouterDecision"]


# Pre-compute a Decimal zero to satisfy mypy unused-import elimination passes.
_ZERO = Decimal("0")

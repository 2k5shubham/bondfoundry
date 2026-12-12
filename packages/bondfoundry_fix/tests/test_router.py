"""Router tests — verify MCP wiring via httpx MockTransport."""

from __future__ import annotations

import json
from decimal import Decimal

import httpx
from bondfoundry_fix.fields import ParsedNewOrder
from bondfoundry_fix.order_router import OrderRouter
from bondfoundry_fix.session_mapping import FixSession


def _session() -> FixSession:
    return FixSession(
        sender_comp_id="OMS01",
        target_comp_id="BONDFOUNDRY",
        tenant_id="demo",
        portfolio_id="demo:treasury",
        fix_actor_id="engine:fix:oms01",
    )


def _order(qty: str = "1000", price: str = "99.5") -> ParsedNewOrder:
    return ParsedNewOrder(
        cl_ord_id="C-1",
        isin="US912828N225",
        side="BUY",
        quantity=Decimal(qty),
        price=Decimal(price),
        ord_type="LIMIT",
        time_in_force=None,
        settl_date=None,
        account=None,
        transact_time="20260527-12:00:00",
    )


def _make_router(responder):
    transport = httpx.MockTransport(responder)
    client = httpx.AsyncClient(transport=transport)
    return OrderRouter(mcp_url="http://mcp.test", client=client)


async def test_router_allows_booked_trade():
    captured: dict[str, object] = {}

    def respond(request: httpx.Request) -> httpx.Response:
        captured["headers"] = dict(request.headers)
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "decision": "Allow",
                "trade_id": "T-42",
            },
        )

    router = _make_router(respond)
    try:
        decision = await router.route_new_order(_order(), session=_session())
    finally:
        await router.aclose()

    assert decision.accepted is True
    assert decision.pending is False
    assert decision.booked_trade_id == "T-42"
    assert captured["headers"]["x-actor-id"] == "engine:fix:oms01"
    assert captured["headers"]["x-tenant-id"] == "demo"
    body = captured["body"]
    assert body["tool"] == "create_trade"
    assert body["args"]["isin"] == "US912828N225"


async def test_router_returns_pending_on_hitl():
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            202,
            json={
                "decision": "RequireHumanApproval",
                "approval_id": "A-9",
                "envelope": {"approval_id": "A-9", "sig": "v1:deadbeef"},
            },
        )

    router = _make_router(respond)
    try:
        decision = await router.route_new_order(_order("100000000"), session=_session())
    finally:
        await router.aclose()

    assert decision.accepted is True
    assert decision.pending is True
    assert decision.approval_envelope == {"approval_id": "A-9", "sig": "v1:deadbeef"}


async def test_router_rejects_unallowed_tool():
    router = _make_router(lambda req: httpx.Response(200, json={}))
    try:
        session = FixSession(
            sender_comp_id="OMS01",
            target_comp_id="BONDFOUNDRY",
            tenant_id="demo",
            portfolio_id="demo:treasury",
            fix_actor_id="engine:fix:oms01",
            allowed_tools=(),  # nothing allowed
        )
        decision = await router.route_new_order(_order(), session=session)
    finally:
        await router.aclose()
    assert decision.accepted is False
    assert "not allowed" in (decision.reject_reason or "")


async def test_router_handles_mcp_deny():
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"decision": "Deny", "reason": "INSUFFICIENT_ROLE"})

    router = _make_router(respond)
    try:
        decision = await router.route_new_order(_order(), session=_session())
    finally:
        await router.aclose()
    assert decision.accepted is False
    assert decision.reject_reason == "INSUFFICIENT_ROLE"


async def test_router_surfaces_transport_failures():
    def respond(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=request)

    router = _make_router(respond)
    try:
        decision = await router.route_new_order(_order(), session=_session())
    finally:
        await router.aclose()
    assert decision.accepted is False
    assert "transport" in (decision.reject_reason or "").lower()

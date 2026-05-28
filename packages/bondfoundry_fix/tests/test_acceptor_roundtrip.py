"""End-to-end TCP round-trip through the FIX acceptor.

Spawns a real acceptor on an OS-assigned port, opens a client socket,
exercises Logon → NewOrderSingle → ExecutionReport (Filled) flow.
The MCP transport is mocked via httpx so we don't need a live engine.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from decimal import Decimal

import httpx
import pytest
import simplefix

from bondfoundry_fix.acceptor import FixAcceptor
from bondfoundry_fix.fields import (
    FixField,
    FixMsgType,
    FixOrdType,
    FixSide,
)
from bondfoundry_fix.order_router import OrderRouter
from bondfoundry_fix.session_mapping import FixSession, SessionMapping


def _logon() -> simplefix.FixMessage:
    msg = simplefix.FixMessage()
    msg.append_pair(FixField.BeginString, "FIX.4.4")
    msg.append_pair(FixField.MsgType, FixMsgType.Logon)
    msg.append_pair(FixField.SenderCompID, "OMS01")
    msg.append_pair(FixField.TargetCompID, "BONDFOUNDRY")
    msg.append_pair(FixField.MsgSeqNum, "1")
    msg.append_pair(FixField.SendingTime, "20260527-12:00:00.000")
    msg.append_pair(FixField.EncryptMethod, "0")
    msg.append_pair(FixField.HeartBtInt, "30")
    return msg


def _new_order() -> simplefix.FixMessage:
    msg = simplefix.FixMessage()
    msg.append_pair(FixField.BeginString, "FIX.4.4")
    msg.append_pair(FixField.MsgType, FixMsgType.NewOrderSingle)
    msg.append_pair(FixField.SenderCompID, "OMS01")
    msg.append_pair(FixField.TargetCompID, "BONDFOUNDRY")
    msg.append_pair(FixField.MsgSeqNum, "2")
    msg.append_pair(FixField.SendingTime, "20260527-12:00:01.000")
    msg.append_pair(FixField.ClOrdID, "C-1")
    msg.append_pair(FixField.Symbol, "US912828N225")
    msg.append_pair(FixField.Side, FixSide.Buy)
    msg.append_pair(FixField.OrderQty, "1000")
    msg.append_pair(FixField.OrdType, FixOrdType.Limit)
    msg.append_pair(FixField.Price, "99.5")
    msg.append_pair(FixField.TransactTime, "20260527-12:00:01")
    return msg


def _bad_order() -> simplefix.FixMessage:
    msg = _new_order()
    msg.append_pair(9999, "smuggled")
    return msg


@asynccontextmanager
async def _live_acceptor(responder):
    mapping = SessionMapping([
        FixSession(
            sender_comp_id="OMS01",
            target_comp_id="BONDFOUNDRY",
            tenant_id="demo",
            portfolio_id="demo:treasury",
            fix_actor_id="engine:fix:oms01",
        ),
    ])
    transport = httpx.MockTransport(responder)
    client = httpx.AsyncClient(transport=transport)
    router = OrderRouter(mcp_url="http://mcp.test", client=client)
    acceptor = FixAcceptor(mapping=mapping, router=router, bind_host="127.0.0.1", bind_port=0)
    await acceptor.start()
    server = acceptor._server  # noqa: SLF001 — test helper
    assert server is not None
    sock = server.sockets[0]
    port = sock.getsockname()[1]
    serve_task = asyncio.create_task(acceptor.serve_forever())
    try:
        yield port
    finally:
        await acceptor.stop()
        serve_task.cancel()
        try:
            await serve_task
        except (asyncio.CancelledError, RuntimeError):
            pass
        await router.aclose()


async def _read_one_message(reader: asyncio.StreamReader) -> simplefix.FixMessage:
    parser = simplefix.FixParser()
    while True:
        chunk = await asyncio.wait_for(reader.read(4096), timeout=2.0)
        if not chunk:
            raise AssertionError("acceptor closed before reply")
        parser.append_buffer(chunk)
        msg = parser.get_message()
        if msg is not None:
            return msg


async def test_logon_then_new_order_returns_filled():
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"decision": "Allow", "trade_id": "T-42"})

    async with _live_acceptor(respond) as port:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(_logon().encode())
        await writer.drain()
        logon_ack = await _read_one_message(reader)
        assert logon_ack.get(FixField.MsgType).decode("ascii") == FixMsgType.Logon

        writer.write(_new_order().encode())
        await writer.drain()
        exec_report = await _read_one_message(reader)
        assert exec_report.get(FixField.MsgType).decode("ascii") == FixMsgType.ExecutionReport
        assert exec_report.get(FixField.ClOrdID).decode("ascii") == "C-1"
        text = (exec_report.get(FixField.Text) or b"").decode("ascii")
        assert "T-42" in text

        writer.close()
        await writer.wait_closed()


async def test_unknown_field_yields_business_reject():
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"decision": "Allow"})

    async with _live_acceptor(respond) as port:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(_logon().encode())
        await writer.drain()
        await _read_one_message(reader)

        writer.write(_bad_order().encode())
        await writer.drain()
        reject = await _read_one_message(reader)
        assert reject.get(FixField.MsgType).decode("ascii") == FixMsgType.BusinessMessageReject
        assert b"9999" in (reject.get(FixField.Text) or b"")
        writer.close()
        await writer.wait_closed()


async def test_unknown_session_pair_refused():
    async with _live_acceptor(lambda req: httpx.Response(200, json={"decision": "Allow"})) as port:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        msg = _logon()
        msg.append_pair(FixField.SenderCompID, "UNKNOWN")
        # simplefix doesn't dedupe; remove the original tag — easier: re-build
        bogus = simplefix.FixMessage()
        bogus.append_pair(FixField.BeginString, "FIX.4.4")
        bogus.append_pair(FixField.MsgType, FixMsgType.Logon)
        bogus.append_pair(FixField.SenderCompID, "UNKNOWN")
        bogus.append_pair(FixField.TargetCompID, "BONDFOUNDRY")
        bogus.append_pair(FixField.MsgSeqNum, "1")
        bogus.append_pair(FixField.SendingTime, "20260527-12:00:00.000")
        writer.write(bogus.encode())
        await writer.drain()
        data = await asyncio.wait_for(reader.read(4096), timeout=2.0)
        assert data == b""  # server closed without ack
        writer.close()
        await writer.wait_closed()

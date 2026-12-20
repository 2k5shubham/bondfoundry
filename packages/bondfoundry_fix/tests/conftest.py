"""In-process governed engine MCP server for router tests.

``governed_engine`` builds the real governed server (``build_app`` +
``build_http_app``): the real FastMCP streamable HTTP app at ``/mcp``, the
real actor-header middleware, the real ``create_trade`` handler and the
real policy gate (``enforce`` -> ``bondfoundry_policy.evaluate`` ->
signed approval envelope or ``PolicyViolation``). Only persistence is
replaced: actor lookup, portfolio roles and audit-chain writes go to
in-memory stand-ins, so no Postgres is needed.
"""

from __future__ import annotations

import asyncio
import itertools
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
ENGINE_BASE = "http://engine.test"
FIX_ACTOR = "engine:fix:oms01"
PORTFOLIO = "demo:treasury"


class _FakeDbSession:
    """Just enough of ``AsyncSession`` for ``create_trade`` + the gate."""

    _ids = itertools.count(1001)

    def __init__(self, store: list[Any]) -> None:
        self._store = store

    async def __aenter__(self) -> _FakeDbSession:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    def add(self, obj: Any) -> None:
        self._store.append(obj)

    async def flush(self) -> None:
        for obj in self._store:
            if getattr(obj, "id", None) is None:
                obj.id = next(self._ids)

    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


@dataclass
class GovernedEngine:
    app: Any
    roles: dict[tuple[str, str], str]
    audit: list[Any] = field(default_factory=list)
    rows: list[Any] = field(default_factory=list)

    def client_factory(self) -> Callable[[dict[str, str]], httpx.AsyncClient]:
        def make(headers: dict[str, str]) -> httpx.AsyncClient:
            return httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app),
                base_url=ENGINE_BASE,
                headers=headers,
            )

        return make


@pytest.fixture
async def governed_engine(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[GovernedEngine]:
    pytest.importorskip("bondfoundry.mcp_server.server")
    from bondfoundry.mcp_server import gate, tools
    from bondfoundry.mcp_server.server import build_app, build_http_app
    from bondfoundry.models import Actor, ActorKind
    from bondfoundry_policy import load_policy_config

    monkeypatch.setenv("BONDFOUNDRY_ENVELOPE_SECRET", "fix-router-test-secret")
    engine = GovernedEngine(app=None, roles={(FIX_ACTOR, PORTFOLIO): "trader"})

    async def resolve_actor(_session: Any, actor_id: str, tenant_id: str) -> Any:
        kind = ActorKind(actor_id.split(":", 1)[0])
        return Actor(id=actor_id, kind=kind, display_name=actor_id, tenant_id=tenant_id)

    async def role_for(_session: Any, actor_id: str, portfolio_id: str | None) -> str | None:
        return engine.roles.get((actor_id, portfolio_id or ""))

    async def add_chained(_session: Any, event: Any) -> None:
        engine.audit.append(event)

    monkeypatch.setattr(gate, "resolve_or_provision", resolve_actor)
    monkeypatch.setattr(gate, "_role_for", role_for)
    monkeypatch.setattr(gate, "_add_chained", add_chained)
    # A fresh process has an empty split-trade ledger; don't let tests share one.
    monkeypatch.setattr(gate, "default_ledger", lambda: None)
    monkeypatch.setattr(tools, "_session_factory", lambda: lambda: _FakeDbSession(engine.rows))

    mcp = build_app(load_policy_config(REPO_ROOT / "config" / "policy.yaml"))
    engine.app = build_http_app(mcp)
    # ASGITransport does not run the app lifespan, so start the session manager
    # here. Its task group must be entered and exited in the same task, and an
    # async fixture's teardown can run in another one, so give it its own task.
    started, stop = asyncio.Event(), asyncio.Event()

    async def run_manager() -> None:
        async with mcp.session_manager.run():
            started.set()
            await stop.wait()

    task = asyncio.create_task(run_manager())
    waiter = asyncio.ensure_future(started.wait())
    await asyncio.wait({task, waiter}, return_when=asyncio.FIRST_COMPLETED)
    waiter.cancel()
    if task.done():
        task.result()  # surface a startup failure
    try:
        yield engine
    finally:
        stop.set()
        await task

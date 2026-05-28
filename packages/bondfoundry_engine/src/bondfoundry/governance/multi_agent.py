"""Tenant-isolated agent registry (AIR-PREV-22).

Tracks every active agent session by ``(tenant_id, llm_actor_id)``.
Cross-session message borrowing is blocked unless both sessions share
``tenant_id`` (and, for elevated cross-agent flows, both hold the
``cross_agent_share`` portfolio role — enforced by the gate, not by
this registry).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field


@dataclass
class AgentSession:
    session_id: str
    tenant_id: str
    llm_actor_id: str
    human_actor_id: str
    portfolio_ids: list[str]
    created_at: float = field(default_factory=time.time)
    last_seen_at: float = field(default_factory=time.time)


class AgentRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_session: dict[str, AgentSession] = {}

    def register(self, session: AgentSession) -> None:
        with self._lock:
            self._by_session[session.session_id] = session

    def touch(self, session_id: str) -> None:
        with self._lock:
            s = self._by_session.get(session_id)
            if s is not None:
                s.last_seen_at = time.time()

    def get(self, session_id: str) -> AgentSession | None:
        with self._lock:
            return self._by_session.get(session_id)

    def peers_in_tenant(self, tenant_id: str) -> list[AgentSession]:
        with self._lock:
            return [s for s in self._by_session.values() if s.tenant_id == tenant_id]

    def assert_same_tenant(self, *, source_id: str, target_id: str) -> AgentSession:
        """Return target session if both are same-tenant; raise otherwise."""
        with self._lock:
            source = self._by_session.get(source_id)
            target = self._by_session.get(target_id)
        if source is None:
            raise PermissionError(f"unknown source session {source_id!r}")
        if target is None:
            raise PermissionError(f"unknown target session {target_id!r}")
        if source.tenant_id != target.tenant_id:
            raise PermissionError(
                f"cross-tenant A2A denied: source tenant {source.tenant_id!r}, "
                f"target tenant {target.tenant_id!r}"
            )
        return target

    def evict(self, session_id: str) -> None:
        with self._lock:
            self._by_session.pop(session_id, None)


_default_registry = AgentRegistry()


def default_registry() -> AgentRegistry:
    return _default_registry


__all__ = ["AgentRegistry", "AgentSession", "default_registry"]

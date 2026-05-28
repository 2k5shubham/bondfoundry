"""Agent-to-agent messaging (AIR-PREV-22 active patterns).

Phase E shipped the registry + tenant isolation; this package wires
actual cross-agent message exchange on top so two agents in the same
tenant can hand off work without going through a human.

Cross-tenant A2A is enforced at the router boundary — every message
goes through ``assert_same_tenant`` before delivery, and the
audit chain records both the sending and receiving session for
the SoD check.
"""

from .peer import A2AMessage, A2APeer, A2AProtocolError
from .router import A2ARouter

__all__ = [
    "A2AMessage",
    "A2APeer",
    "A2AProtocolError",
    "A2ARouter",
]

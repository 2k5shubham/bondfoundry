"""Session-bound OIDC state — binds the state cookie to a server-side nonce.

The previous OIDC flow stored the PKCE verifier + ``next`` URL in a
signed cookie. An attacker who captured the cookie (XSS, MITM, or a
malicious browser extension) could replay the callback with their own
authorization code and have it land in a session their target was
about to start.

This module adds a small server-side nonce store. The state payload
carries a random ``nonce`` that's also written to the store with a
TTL. The callback rejects any state whose nonce isn't in the store at
verification time, so a stolen cookie is useless without the
server-side row.

Store implementations:

- :class:`InMemoryNonceStore` — default, single-process correct.
- :class:`PostgresNonceStore` — for multi-process deployments; the
  engine wires this up when ``BONDFOUNDRY_STATE_BACKEND=postgres``
  (deferred to Phase D).
"""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Protocol


class NonceStore(Protocol):
    def put(self, nonce: str, ttl_seconds: float) -> None: ...
    def consume(self, nonce: str) -> bool: ...
    def gc(self) -> int: ...


@dataclass
class InMemoryNonceStore:
    """Default store; one entry per pending OAuth flow.

    Auto-garbage-collects expired entries on every read.
    """

    _entries: dict[str, float] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def put(self, nonce: str, ttl_seconds: float) -> None:
        with self._lock:
            self._entries[nonce] = time.time() + ttl_seconds

    def consume(self, nonce: str) -> bool:
        """Return True iff nonce was present + unexpired. Removes it either way."""
        now = time.time()
        with self._lock:
            self._gc_locked(now)
            expiry = self._entries.pop(nonce, None)
            if expiry is None:
                return False
            return expiry > now

    def gc(self) -> int:
        with self._lock:
            return self._gc_locked(time.time())

    def _gc_locked(self, now: float) -> int:
        expired = [n for n, exp in self._entries.items() if exp <= now]
        for n in expired:
            self._entries.pop(n, None)
        return len(expired)


_default_store = InMemoryNonceStore()


def default_store() -> NonceStore:
    return _default_store


def mint_nonce(*, ttl_seconds: float) -> str:
    """Generate + register a new server-side nonce. Returns the nonce."""
    nonce = secrets.token_urlsafe(32)
    default_store().put(nonce, ttl_seconds)
    return nonce


def consume_nonce(nonce: str) -> bool:
    """Verify + remove a nonce. Returns True iff the nonce was valid."""
    return default_store().consume(nonce)


__all__ = [
    "InMemoryNonceStore",
    "NonceStore",
    "consume_nonce",
    "default_store",
    "mint_nonce",
]

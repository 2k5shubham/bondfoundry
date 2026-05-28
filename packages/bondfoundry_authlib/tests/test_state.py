"""Session-bound state nonce — prevents OAuth state replay."""

from __future__ import annotations

import time

from bondfoundry_authlib.state import InMemoryNonceStore


def test_minted_nonce_is_consumed_once() -> None:
    store = InMemoryNonceStore()
    store.put("abc", ttl_seconds=60)
    assert store.consume("abc") is True
    # Second consume must fail — single-use semantics.
    assert store.consume("abc") is False


def test_unknown_nonce_rejected() -> None:
    store = InMemoryNonceStore()
    assert store.consume("never-issued") is False


def test_expired_nonce_rejected() -> None:
    store = InMemoryNonceStore()
    store.put("expires-fast", ttl_seconds=0.01)
    time.sleep(0.05)
    assert store.consume("expires-fast") is False


def test_gc_removes_expired_entries() -> None:
    store = InMemoryNonceStore()
    store.put("old", ttl_seconds=0.01)
    store.put("fresh", ttl_seconds=60)
    time.sleep(0.05)
    removed = store.gc()
    assert removed >= 1
    assert store.consume("old") is False
    assert store.consume("fresh") is True

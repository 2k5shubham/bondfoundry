"""Signed-cookie session round-trip + revocation tests."""

from __future__ import annotations

import time

import pytest
from bondfoundry_authlib.oidc import OIDCSession
from bondfoundry_authlib.sessions import (
    decode_session,
    encode_session,
)
from fastapi import HTTPException


@pytest.fixture(autouse=True)
def _session_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "BONDFOUNDRY_SESSION_SECRET",
        "test-only-secret-0123456789abcdef0123456789abcdef",
    )


def _session(actor_id: str = "human:oidc:abc") -> OIDCSession:
    now = time.time()
    return OIDCSession(
        actor_id=actor_id,
        display_name="Alice",
        issued_at=now,
        expires_at=now + 3600,
        raw_claims={"sub": "abc", "email": "alice@example.com"},
    )


def test_roundtrip_preserves_session() -> None:
    s = _session()
    token = encode_session(s)
    decoded = decode_session(token)
    assert decoded.actor_id == s.actor_id
    assert decoded.display_name == s.display_name
    assert decoded.raw_claims == s.raw_claims


def test_expired_session_raises_401() -> None:
    token = encode_session(_session())
    # itsdangerous compares integer ages; sleep > max_age + 1 to be safe.
    time.sleep(2.1)
    with pytest.raises(HTTPException) as exc_info:
        decode_session(token, max_age=1)
    assert exc_info.value.status_code == 401
    assert "expired" in str(exc_info.value.detail)


def test_invalid_signature_raises_401(monkeypatch: pytest.MonkeyPatch) -> None:
    token = encode_session(_session())
    # Rotate the secret — token signed with old secret no longer verifies.
    monkeypatch.setenv("BONDFOUNDRY_SESSION_SECRET", "different-secret-after-rotation-32")
    with pytest.raises(HTTPException) as exc_info:
        decode_session(token)
    assert exc_info.value.status_code == 401
    assert "invalid" in str(exc_info.value.detail).lower()


def test_missing_secret_raises_runtime_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BONDFOUNDRY_SESSION_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="BONDFOUNDRY_SESSION_SECRET"):
        encode_session(_session())

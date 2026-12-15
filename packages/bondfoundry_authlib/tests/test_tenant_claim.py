"""BONDFOUNDRY_OIDC_TENANT_CLAIM: tenant from a verified claim, carried to request.state (#61)."""

from __future__ import annotations

import time
from typing import Any

import pytest
from bondfoundry_authlib import backend as backend_mod
from bondfoundry_authlib.backend import AuthError
from bondfoundry_authlib.middleware import install_auth_middleware
from bondfoundry_authlib.oidc import OIDCBackend, OIDCConfig, OIDCSession, load_oidc_config
from bondfoundry_authlib.sessions import SESSION_COOKIE_NAME, decode_session, encode_session
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from itsdangerous import URLSafeTimedSerializer

SECRET = "test-only-secret-0123456789abcdef0123456789abcdef"


@pytest.fixture(autouse=True)
def _session_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BONDFOUNDRY_SESSION_SECRET", SECRET)


def _config(tenant_claim: str | None) -> OIDCConfig:
    return OIDCConfig(
        issuer="https://idp.example.test",
        client_id="bondfoundry",
        client_secret="",
        redirect_uri="http://localhost/auth/callback",
        tenant_claim=tenant_claim,
    )


# --- config ------------------------------------------------------------------


def _oidc_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BONDFOUNDRY_OIDC_ISSUER", "https://idp.example.test")
    monkeypatch.setenv("BONDFOUNDRY_OIDC_CLIENT_ID", "bondfoundry")
    monkeypatch.setenv("BONDFOUNDRY_OIDC_REDIRECT_URI", "http://localhost/auth/callback")


def test_tenant_claim_is_unset_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    _oidc_env(monkeypatch)
    monkeypatch.delenv("BONDFOUNDRY_OIDC_TENANT_CLAIM", raising=False)
    assert load_oidc_config().tenant_claim is None


def test_tenant_claim_read_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    _oidc_env(monkeypatch)
    monkeypatch.setenv("BONDFOUNDRY_OIDC_TENANT_CLAIM", "bondfoundry_tenant")
    assert load_oidc_config().tenant_claim == "bondfoundry_tenant"


# --- claims to tenant ----------------------------------------------------------


def test_claim_becomes_tenant_id() -> None:
    backend = OIDCBackend(_config("bondfoundry_tenant"))
    result = backend.claims_to_result({"sub": "abc", "bondfoundry_tenant": "fund-a"})
    assert result.actor_id == "human:oidc:abc"
    assert result.tenant_id == "fund-a"


def test_no_tenant_claim_configured_gives_none() -> None:
    backend = OIDCBackend(_config(None))
    result = backend.claims_to_result({"sub": "abc", "bondfoundry_tenant": "fund-a"})
    assert result.tenant_id is None


@pytest.mark.parametrize(
    "claims",
    [
        {"sub": "abc"},
        {"sub": "abc", "bondfoundry_tenant": ""},
        {"sub": "abc", "bondfoundry_tenant": ["fund-a", "fund-b"]},
        {"sub": "abc", "bondfoundry_tenant": 7},
    ],
)
def test_configured_claim_missing_or_not_a_string_is_refused(claims: dict[str, Any]) -> None:
    backend = OIDCBackend(_config("bondfoundry_tenant"))
    with pytest.raises(AuthError, match="bondfoundry_tenant"):
        backend.claims_to_result(claims)


# --- session cookie ------------------------------------------------------------


def _session(tenant_id: str | None) -> OIDCSession:
    now = time.time()
    return OIDCSession(
        actor_id="human:oidc:abc",
        display_name="Alice",
        issued_at=now,
        expires_at=now + 3600,
        raw_claims={"sub": "abc"},
        tenant_id=tenant_id,
    )


def test_session_round_trip_keeps_tenant() -> None:
    assert decode_session(encode_session(_session("fund-a"))).tenant_id == "fund-a"


def test_cookie_from_before_the_tenant_field_still_decodes() -> None:
    now = time.time()
    legacy = URLSafeTimedSerializer(SECRET, salt="bondfoundry-session").dumps(
        {
            "actor_id": "human:oidc:abc",
            "display_name": "Alice",
            "issued_at": now,
            "expires_at": now + 3600,
            "raw_claims": {},
        }
    )
    assert decode_session(legacy).tenant_id is None


# --- middleware puts the verified tenant on request.state ----------------------


def _app() -> FastAPI:
    app = FastAPI()
    install_auth_middleware(app)

    @app.get("/whoami")
    def whoami(request: Request) -> dict[str, Any]:
        return {
            "actor_id": request.state.actor_id,
            "tenant_id": request.state.tenant_id,
        }

    return app


def test_session_tenant_lands_on_request_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BONDFOUNDRY_ENV", "prod")
    monkeypatch.setenv("BONDFOUNDRY_AUTH_BACKEND", "header-trust")
    client = TestClient(_app())
    client.cookies.set(SESSION_COOKIE_NAME, encode_session(_session("fund-a")))
    r = client.get("/whoami", headers={"X-Tenant-Id": "fund-b"})
    assert r.json() == {"actor_id": "human:oidc:abc", "tenant_id": "fund-a"}


class _StubOIDC(OIDCBackend):
    """Skips the JWKS fetch; the claims stand in for a verified token."""

    def validate_token(self, token: str) -> dict[str, Any]:
        return {"sub": "bob", "bondfoundry_tenant": token}


def test_bearer_tenant_lands_on_request_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BONDFOUNDRY_ENV", "prod")
    monkeypatch.setenv("BONDFOUNDRY_AUTH_BACKEND", "oidc")
    monkeypatch.setitem(backend_mod._BACKENDS, "oidc", _StubOIDC(_config("bondfoundry_tenant")))
    client = TestClient(_app())
    r = client.get("/whoami", headers={"Authorization": "Bearer fund-a"})
    assert r.json() == {"actor_id": "human:oidc:bob", "tenant_id": "fund-a"}


def test_header_trust_never_sets_tenant_from_a_header(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BONDFOUNDRY_ENV", "prod")
    monkeypatch.setenv("BONDFOUNDRY_AUTH_BACKEND", "header-trust")
    client = TestClient(_app())
    r = client.get("/whoami", headers={"X-Actor-Id": "human:alice", "X-Tenant-Id": "fund-b"})
    assert r.json() == {"actor_id": "human:alice", "tenant_id": None}

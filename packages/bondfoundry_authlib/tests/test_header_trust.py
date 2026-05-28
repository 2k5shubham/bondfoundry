"""HeaderTrustBackend tests."""

from __future__ import annotations

import pytest
from bondfoundry_authlib.backend import AuthError, HeaderTrustBackend


def test_prefixed_actor_id_accepted_as_is() -> None:
    b = HeaderTrustBackend(header="x-actor-id", auto_prefix="human:proxy")
    result = b.resolve({"X-Actor-Id": "human:oidc:abc"})
    assert result.actor_id == "human:oidc:abc"


def test_bare_value_auto_prefixed() -> None:
    b = HeaderTrustBackend(header="cf-access-authenticated-user-email", auto_prefix="human:proxy")
    result = b.resolve({"Cf-Access-Authenticated-User-Email": "alice@example.com"})
    assert result.actor_id == "human:proxy:alice@example.com"
    assert result.display_name == "alice@example.com"


def test_missing_header_raises() -> None:
    b = HeaderTrustBackend(header="x-actor-id")
    with pytest.raises(AuthError, match="missing required x-actor-id"):
        b.resolve({})


def test_unknown_prefix_refused() -> None:
    b = HeaderTrustBackend(header="x-actor-id", auto_prefix="human:proxy")
    with pytest.raises(AuthError, match="no recognised prefix"):
        b.resolve({"X-Actor-Id": "robot:bot-1"})


def test_empty_auto_prefix_disables_autoprefix() -> None:
    b = HeaderTrustBackend(header="x-user", auto_prefix="")
    with pytest.raises(AuthError, match="no recognised prefix"):
        b.resolve({"X-User": "alice"})


def test_env_overrides_picked_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BONDFOUNDRY_HEADER_TRUST_HEADER", "x-auth-request-email")
    monkeypatch.setenv("BONDFOUNDRY_HEADER_TRUST_PREFIX", "human:sso")
    b = HeaderTrustBackend()
    result = b.resolve({"X-Auth-Request-Email": "bob@example.com"})
    assert result.actor_id == "human:sso:bob@example.com"

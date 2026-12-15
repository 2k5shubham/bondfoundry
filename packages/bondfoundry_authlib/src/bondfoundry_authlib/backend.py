"""Auth backend abstraction — Protocol + registry + the header-trust default.

Every request lands on a backend that turns "this set of HTTP headers"
into "this actor_id" or raises. Backends are stateless; any caching
(JWKS keys, etc.) is internal to the backend instance.

The trust boundary is documented in ``SECURITY.md``. Exposing
``HeaderTrustBackend`` to the open internet without an upstream proxy
that validates an IdP is a critical misconfiguration — anyone can set
``X-Actor-Id`` and you have no auth at all.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

# ---------------------------------------------------------------------------
# Result / exception types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AuthResult:
    """The result of resolving a request to an actor."""

    actor_id: str
    display_name: str | None = None
    claims: dict[str, Any] | None = None
    # Tenant asserted by a verified credential (the OIDC tenant claim).
    # None when the backend cannot vouch for one, e.g. header-trust.
    tenant_id: str | None = None


class AuthError(RuntimeError):
    """Raised when authentication fails. The middleware converts to HTTP 401."""


# ---------------------------------------------------------------------------
# Protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class AuthBackend(Protocol):
    """The AuthBackend Protocol every backend implements."""

    name: str

    def resolve(self, request_headers: dict[str, str]) -> AuthResult:
        """Resolve a request to an :class:`AuthResult`.

        ``request_headers`` is a case-insensitive dict of HTTP headers.
        Implementations should raise :class:`AuthError` with a
        public-safe message on any failure.
        """
        ...


# ---------------------------------------------------------------------------
# HeaderTrustBackend
# ---------------------------------------------------------------------------


class HeaderTrustBackend:
    """Trust an upstream-proxy header to identify the actor.

    Configured via env:

    - ``BONDFOUNDRY_HEADER_TRUST_HEADER`` — which header carries the actor
      identity. Default ``x-actor-id``. Override when fronted by
      Cloudflare Access (``cf-access-authenticated-user-email``),
      oauth2-proxy (``x-auth-request-email``), or an ingress with a
      different convention.
    - ``BONDFOUNDRY_HEADER_TRUST_PREFIX`` — prefix to prepend when the
      upstream header carries a bare value (e.g. an email). Default
      ``human:proxy``. Set to an empty string to disable auto-prefixing
      and require an explicit ``human:*``/``llm:*``/``engine:*`` prefix.
    """

    name = "header-trust"

    _KNOWN_PREFIXES = frozenset({"human", "llm", "engine"})

    def __init__(
        self,
        *,
        header: str | None = None,
        auto_prefix: str | None = None,
    ):
        resolved_header = header or os.environ.get("BONDFOUNDRY_HEADER_TRUST_HEADER", "x-actor-id")
        self.header = resolved_header.lower()
        if auto_prefix is None:
            auto_prefix = os.environ.get("BONDFOUNDRY_HEADER_TRUST_PREFIX", "human:proxy")
        self.auto_prefix = auto_prefix

    def resolve(self, request_headers: dict[str, str]) -> AuthResult:
        normalized = {k.lower(): v for k, v in request_headers.items()}
        actor_id = normalized.get(self.header)
        if not actor_id:
            raise AuthError(
                f"missing required {self.header} header — see SECURITY.md "
                "for the expected deployment topology"
            )

        first_segment = actor_id.split(":", 1)[0]
        if first_segment in self._KNOWN_PREFIXES:
            return AuthResult(actor_id=actor_id, display_name=actor_id)
        if ":" in actor_id:
            raise AuthError(
                f"actor_id {actor_id!r} has no recognised prefix; expected "
                "human:* / llm:* / engine:*. Bare upstream values like "
                "emails are auto-prefixed; this value already carries a "
                "colon-separated structure that doesn't match the SoD "
                "model — fix the upstream auth layer."
            )
        if not self.auto_prefix:
            raise AuthError(
                f"actor_id {actor_id!r} has no recognised prefix; expected "
                "human:* / llm:* / engine:*. To accept bare upstream values, "
                "set BONDFOUNDRY_HEADER_TRUST_PREFIX (default 'human:proxy')."
            )
        prefixed = f"{self.auto_prefix}:{actor_id}"
        return AuthResult(actor_id=prefixed, display_name=actor_id)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


_BACKENDS: dict[str, AuthBackend] = {}


def register_auth_backend(name: str, backend: AuthBackend) -> None:
    """Register a custom auth backend (mTLS, session-cookie, custom HMAC...)."""
    _BACKENDS[name] = backend


def get_auth_backend(name: str | None = None) -> AuthBackend:
    """Resolve an auth backend by name.

    If ``name`` is None, reads ``BONDFOUNDRY_AUTH_BACKEND`` from the
    environment, defaulting to ``header-trust``.
    """
    resolved = name or os.environ.get("BONDFOUNDRY_AUTH_BACKEND", "header-trust")
    if resolved == "header-trust":
        return HeaderTrustBackend()  # fresh each call so env tweaks take effect
    if resolved not in _BACKENDS:
        raise KeyError(
            f"Unknown auth backend {resolved!r}. "
            f"Registered: {sorted(['header-trust', *_BACKENDS])}."
        )
    return _BACKENDS[resolved]


__all__ = [
    "AuthBackend",
    "AuthError",
    "AuthResult",
    "HeaderTrustBackend",
    "get_auth_backend",
    "register_auth_backend",
]

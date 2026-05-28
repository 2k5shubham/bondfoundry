"""TTL-cached JWKS with force-refresh on signature failure.

The previous implementation cached the JWKS forever in an instance var;
if the IdP rotated keys (security incident, scheduled rotation), every
new token failed validation until the process restarted.

This wrapper:

- Caches the JWKS for ``JWKS_TTL_SECONDS`` (default 1 hour).
- On signature-validation failure, force-refetches once and retries —
  catches the common "key rotated since last fetch" case without
  paying an HTTP round-trip on every request.
- Thread-safe via a single ``threading.Lock``; safe under async too
  since the lock is held for the brief HTTP fetch only.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from dataclasses import dataclass, field

import httpx
from authlib.jose import JsonWebKey, JsonWebToken
from authlib.jose.errors import BadSignatureError, JoseError

logger = logging.getLogger("bondfoundry_authlib.jwks")

DEFAULT_TTL_SECONDS = float(os.environ.get("BONDFOUNDRY_JWKS_TTL_SECONDS", "3600"))


@dataclass
class JWKSCache:
    """A single JWKS endpoint with TTL + on-failure refresh.

    Construct one per OIDC backend instance. Calls to :meth:`get` return
    a cached :class:`JsonWebKey` until the TTL expires; calls to
    :meth:`get_or_refresh` first try the cached copy and, if a supplied
    callback raises ``BadSignatureError``, force-refetch and retry once.
    """

    jwks_url: str
    ttl_seconds: float = DEFAULT_TTL_SECONDS
    timeout: float = 10.0
    _jwks: JsonWebKey | None = field(default=None, init=False, repr=False)
    _expires_at: float = field(default=0.0, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def get(self) -> JsonWebKey:
        """Return the cached JWKS, refreshing when the TTL has passed."""
        with self._lock:
            if self._jwks is not None and time.time() < self._expires_at:
                return self._jwks
            self._refresh_locked()
            assert self._jwks is not None
            return self._jwks

    def force_refresh(self) -> JsonWebKey:
        with self._lock:
            self._refresh_locked()
            assert self._jwks is not None
            return self._jwks

    def _refresh_locked(self) -> None:
        resp = httpx.get(self.jwks_url, timeout=self.timeout)
        resp.raise_for_status()
        self._jwks = JsonWebKey.import_key_set(resp.json())
        self._expires_at = time.time() + self.ttl_seconds
        logger.info(
            "JWKS refreshed",
            extra={"jwks_url": self.jwks_url, "ttl_seconds": self.ttl_seconds},
        )


def validate_with_rotation(
    token: str,
    *,
    cache: JWKSCache,
    issuer: str,
    audience: str,
    algos: list[str] | None = None,
) -> dict:
    """Validate an IdP JWT against the cached JWKS; refresh once on failure.

    Returns the decoded claims dict. Raises :class:`JoseError` on any
    validation failure that survives one cache refresh.
    """
    algos = algos or ["RS256", "ES256"]
    jws = JsonWebToken(algos)

    def _decode(jwks: JsonWebKey) -> dict:
        decoded = jws.decode(
            token,
            key=jwks,
            claims_options={
                "iss": {"essential": True, "value": issuer},
                "aud": {"essential": True, "values": [audience]},
                "exp": {"essential": True},
            },
        )
        decoded.validate()
        return dict(decoded)

    try:
        return _decode(cache.get())
    except BadSignatureError:
        logger.info("JWKS validation failed; refreshing + retrying once")
        return _decode(cache.force_refresh())
    except JoseError:
        # Non-signature failures (expired, wrong issuer, etc.) don't get a retry.
        raise


__all__ = ["DEFAULT_TTL_SECONDS", "JWKSCache", "validate_with_rotation"]

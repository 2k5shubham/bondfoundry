"""JWKS TTL cache + rotation tests."""

from __future__ import annotations

import time
from unittest.mock import patch

import pytest
import respx
import httpx

from bondfoundry_authlib.jwks import JWKSCache


_FAKE_JWKS = {
    "keys": [
        {
            "kty": "RSA",
            "kid": "test-key-1",
            "use": "sig",
            "alg": "RS256",
            "n": "0vx7agoebGcQSuuPiLJXZptN9nndrQmbXEps2aiAFbWhM78LhWx4cbbfAAtVT86zwu1RK7aPFFxuhDR1L6tSoc_BJECPebWKRXjBZCiFV4n3oknjhMstn64tZ_2W-5JsGY4Hc5n9yBXArwl93lqt7_RN5w6Cf0h4QyQ5v-65YGjQR0_FDW2QvzqY368QQMicAtaSqzs8KJZgnYb9c7d0zgdAZHzu6qMQvRL5hajrn1n91CbOpbISD08qNLyrdkt-bFTWhAI4vMQFh6WeZu0fM4lFd2NcRwr3XPksINHaQ-G_xBniIqbw0Ls1jF44-csFCur-kEgU8awapJzKnqDKgw",
            "e": "AQAB",
        }
    ]
}


@respx.mock
def test_jwks_cached_on_first_get() -> None:
    cache = JWKSCache(jwks_url="https://example.com/jwks.json", ttl_seconds=60)
    route = respx.get("https://example.com/jwks.json").mock(
        return_value=httpx.Response(200, json=_FAKE_JWKS)
    )
    cache.get()
    cache.get()
    cache.get()
    assert route.call_count == 1, "cached gets should not re-fetch within TTL"


@respx.mock
def test_jwks_refetched_after_ttl() -> None:
    cache = JWKSCache(jwks_url="https://example.com/jwks.json", ttl_seconds=0.01)
    route = respx.get("https://example.com/jwks.json").mock(
        return_value=httpx.Response(200, json=_FAKE_JWKS)
    )
    cache.get()
    time.sleep(0.05)
    cache.get()
    assert route.call_count == 2


@respx.mock
def test_force_refresh_always_fetches() -> None:
    cache = JWKSCache(jwks_url="https://example.com/jwks.json", ttl_seconds=3600)
    route = respx.get("https://example.com/jwks.json").mock(
        return_value=httpx.Response(200, json=_FAKE_JWKS)
    )
    cache.get()
    cache.force_refresh()
    cache.force_refresh()
    assert route.call_count == 3


@respx.mock
def test_jwks_http_error_raises() -> None:
    cache = JWKSCache(jwks_url="https://example.com/jwks.json")
    respx.get("https://example.com/jwks.json").mock(return_value=httpx.Response(500))
    with pytest.raises(httpx.HTTPStatusError):
        cache.get()

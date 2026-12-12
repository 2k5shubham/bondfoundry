"""Bloomberg + Refinitiv curve adapter tests via fixture replay.

Live credentials aren't available in CI; these tests replay sanitised
JSON fixtures so the adapter's parsing + currency mapping is exercised
on every PR. The recorded-fixture pattern is documented in
``documentation/integrations/market-data-{bloomberg,refinitiv}.md``.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from bondfoundry.integrations import BloombergCurveProvider, RefinitivCurveProvider
from bondfoundry.models.curve import CurveSource

FIXTURES = Path(__file__).parent / "fixtures"


# ---- Bloomberg --------------------------------------------------------


async def test_bloomberg_fixture_replay_usd():
    provider = BloombergCurveProvider.from_fixture(FIXTURES / "bloomberg")
    curve = await provider.get_curve(date(2026, 5, 27), "USD")
    assert curve is not None
    assert curve.currency == "USD"
    rates = {p.term: p.rate for p in curve.points}
    assert Decimal("0.0495") == rates[Decimal("0.25")]  # 3M, normalised from %
    assert Decimal("0.0435") == rates[Decimal("10")]  # 10Y
    assert provider.source is CurveSource.BLOOMBERG


async def test_bloomberg_fixture_replay_eur():
    provider = BloombergCurveProvider.from_fixture(FIXTURES / "bloomberg")
    curve = await provider.get_curve(date(2026, 5, 27), "EUR")
    assert curve is not None
    rates = {p.term: p.rate for p in curve.points}
    assert Decimal("0.0285") == rates[Decimal("10")]


async def test_bloomberg_unknown_currency_returns_none():
    provider = BloombergCurveProvider.from_fixture(FIXTURES / "bloomberg")
    assert await provider.get_curve(date(2026, 5, 27), "MXN") is None


async def test_bloomberg_missing_fixture_returns_none():
    provider = BloombergCurveProvider.from_fixture(FIXTURES / "bloomberg")
    assert await provider.get_curve(date(1999, 1, 1), "USD") is None


async def test_bloomberg_unconfigured_provider_returns_none():
    """No fixture + no HAPI + no app_name → returns None, doesn't raise."""
    provider = BloombergCurveProvider()
    assert await provider.get_curve(date(2026, 5, 27), "USD") is None


async def test_bloomberg_hapi_transport_via_mock():
    """Hit the HAPI path via httpx.MockTransport."""

    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "ticker": "YCSW0023",
                "as_of": "2026-05-27",
                "rates": {"3M": 4.95, "10Y": 4.35},
            },
        )

    # We can't inject the AsyncClient into the provider, so monkey-patch
    # httpx.AsyncClient.__aenter__'s side effects by overriding
    # the timeout-only constructor with a mock transport.
    provider = BloombergCurveProvider(
        hapi_url="https://hapi.test", hapi_user="x", hapi_password="y"
    )

    original_AsyncClient = httpx.AsyncClient

    def patched(**kw):
        return original_AsyncClient(
            transport=httpx.MockTransport(respond),
            **{k: v for k, v in kw.items() if k != "transport"},
        )

    httpx.AsyncClient = patched  # type: ignore[misc]
    try:
        curve = await provider.get_curve(date(2026, 5, 27), "USD")
    finally:
        httpx.AsyncClient = original_AsyncClient  # type: ignore[misc]

    assert curve is not None
    rates = {p.term: p.rate for p in curve.points}
    assert Decimal("0.0435") == rates[Decimal("10")]


# ---- Refinitiv --------------------------------------------------------


async def test_refinitiv_fixture_replay_usd():
    provider = RefinitivCurveProvider.from_fixture(FIXTURES / "refinitiv")
    curve = await provider.get_curve(date(2026, 5, 27), "USD")
    assert curve is not None
    assert curve.currency == "USD"
    rates = {p.term: p.rate for p in curve.points}
    assert Decimal("0.0435") == rates[Decimal("10")]
    assert provider.source is CurveSource.REFINITIV


async def test_refinitiv_fixture_replay_gbp():
    provider = RefinitivCurveProvider.from_fixture(FIXTURES / "refinitiv")
    curve = await provider.get_curve(date(2026, 5, 27), "GBP")
    assert curve is not None
    rates = {p.term: p.rate for p in curve.points}
    assert Decimal("0.0420") == rates[Decimal("10")]


async def test_refinitiv_unknown_currency_returns_none():
    provider = RefinitivCurveProvider.from_fixture(FIXTURES / "refinitiv")
    assert await provider.get_curve(date(2026, 5, 27), "MXN") is None


async def test_refinitiv_unconfigured_provider_returns_none():
    provider = RefinitivCurveProvider()
    assert await provider.get_curve(date(2026, 5, 27), "USD") is None


@pytest.mark.skipif(
    True, reason="live tests require REFINITIV_APP_KEY (gate behind BONDFOUNDRY_REF_LIVE=1)"
)
async def test_refinitiv_live_smoke():  # pragma: no cover — live-only
    """Reserved for live runs; skipped in CI."""
    raise AssertionError("never reached in CI")

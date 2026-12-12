"""QuantLib backend smoke test — skipped when QuantLib isn't installed."""

from __future__ import annotations

import math
from datetime import date
from decimal import Decimal

import pytest
from bondfoundry.pricing_quantlib import QuantLibBondPricingEngine

pytestmark = pytest.mark.skipif(
    not QuantLibBondPricingEngine.is_available(), reason="QuantLib not installed"
)

CURVE = [
    (Decimal("0.25"), Decimal("0.043")),
    (Decimal("1"), Decimal("0.041")),
    (Decimal("2"), Decimal("0.039")),
    (Decimal("5"), Decimal("0.040")),
    (Decimal("10"), Decimal("0.0445")),
    (Decimal("30"), Decimal("0.049")),
]


def test_prices_10y_semiannual_usd_bond_near_par() -> None:
    result = QuantLibBondPricingEngine().price_bond(
        currency="USD",
        issue_date=date(2023, 11, 15),
        maturity_date=date(2033, 11, 15),
        coupon_rate=Decimal("0.0425"),
        face_value=Decimal("100"),
        coupon_frequency=2,
        yield_curve_points=CURVE,
        as_of=date(2025, 6, 2),
    )
    clean = float(result["clean"])
    assert math.isfinite(clean)
    assert abs(clean - 100.0) < 2.0
    assert result["dirty"] > result["clean"]
    assert Decimal("0.03") < result["ytm"] < Decimal("0.06")

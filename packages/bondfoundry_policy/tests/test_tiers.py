"""Tests for the tool→tier registry + role helper."""

from __future__ import annotations

import pytest
from bondfoundry_policy.tiers import TOOL_TIER, Tier, role_satisfies_tier, tier_for_tool


def test_every_tool_has_a_tier() -> None:
    for tool, tier in TOOL_TIER.items():
        assert isinstance(tier, Tier), f"{tool} has non-Tier value {tier!r}"


def test_tier_for_tool_known() -> None:
    assert tier_for_tool("price_bond") is Tier.T0
    assert tier_for_tool("create_trade") is Tier.T2
    assert tier_for_tool("delete_instrument") is Tier.T3


def test_tier_for_tool_unknown_raises() -> None:
    with pytest.raises(ValueError, match="not registered"):
        tier_for_tool("definitely_not_a_real_tool")


@pytest.mark.parametrize(
    "role,tier,ok",
    [
        (None, Tier.T0, True),
        ("viewer", Tier.T0, True),
        ("viewer", Tier.T1, False),
        ("trader", Tier.T1, True),
        ("trader", Tier.T2, True),
        ("trader", Tier.T3, False),
        ("manager", Tier.T3, True),
        (None, Tier.T1, False),
    ],
)
def test_role_satisfies_tier(role: str | None, tier: Tier, ok: bool) -> None:
    assert role_satisfies_tier(role, tier) is ok

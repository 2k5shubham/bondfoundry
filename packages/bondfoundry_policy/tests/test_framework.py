"""FINOS AIGF v2.0 framework + catalog tests."""

from __future__ import annotations

from bondfoundry_policy import (
    TOOL_FRAMEWORK_REF,
    TOOL_TIER,
    AIRMitigationId,
    AIRRiskId,
    AuditTier,
    EvidenceClass,
    FrameworkRef,
    framework_ref_for,
    uncovered_tools,
)


def test_all_air_ids_have_air_prefix() -> None:
    for r in AIRRiskId:
        assert r.value.startswith("AIR-")
    for m in AIRMitigationId:
        assert m.value.startswith("AIR-")


def test_framework_ref_roundtrip() -> None:
    ref = FrameworkRef(
        controls=[AIRMitigationId.DECISION_AUDIT.value],
        risks_addressed=[AIRRiskId.SEGREGATION_OF_DUTIES.value],
        tier=AuditTier.T3_HASH_CHAINED_TAMPER_EVIDENT.value,
        evidence_class=EvidenceClass.APPROVAL.value,
        cross_refs={"EU-AI-ACT": ["Art-14"]},
    )
    d = ref.to_dict()
    assert d["controls"] == ["AIR-DET-21"]
    assert d["risks_addressed"] == ["AIR-OP-4"]
    assert d["tier"] == 3
    restored = FrameworkRef.from_dict(d)
    assert restored == ref


def test_every_registered_tool_has_a_framework_ref() -> None:
    uncovered = uncovered_tools(list(TOOL_TIER))
    assert uncovered == [], f"tools missing framework_ref: {uncovered}"


def test_t3_tools_carry_t3_tier() -> None:
    from bondfoundry_policy import Tier

    for tool, tier in TOOL_TIER.items():
        if tier is Tier.T3:
            ref = framework_ref_for(tool)
            assert ref.tier == AuditTier.T3_HASH_CHAINED_TAMPER_EVIDENT.value, (
                f"{tool} is T3 but framework_ref.tier = {ref.tier}"
            )


def test_t3_tools_address_segregation_of_duties() -> None:
    from bondfoundry_policy import Tier

    sod = AIRRiskId.SEGREGATION_OF_DUTIES.value
    for tool, tier in TOOL_TIER.items():
        if tier is Tier.T3:
            ref = framework_ref_for(tool)
            assert sod in ref.risks_addressed, f"{tool} is T3 but doesn't address SoD"


def test_create_trade_carries_all_expected_controls() -> None:
    ref = framework_ref_for("create_trade")
    assert AIRMitigationId.DECISION_AUDIT.value in ref.controls
    assert AIRRiskId.HUMAN_IN_THE_LOOP.value in ref.risks_addressed
    assert AIRRiskId.AGENT_ACTION_AUTHZ_BYPASS.value in ref.risks_addressed


def test_unknown_tool_returns_generic_ref() -> None:
    ref = framework_ref_for("never-a-real-tool")
    assert ref.controls == [AIRMitigationId.DECISION_AUDIT.value]
    assert ref.tier == AuditTier.T1_DECISION_AND_OUTCOME.value

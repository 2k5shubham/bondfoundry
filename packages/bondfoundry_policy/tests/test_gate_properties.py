"""Hypothesis property tests for the policy gate.

The gate is the SOX-relevant control: every state-changing tool routes
through ``evaluate``. Property tests assert invariants that must hold
across the entire decision matrix, not just the fixed examples in
``test_gate.py``. Failing assertions surface decision-matrix gaps
(e.g. a tier+actor+notional combination that produces Allow when both
materiality and SoD should bite).

Strategies build inputs in the exact shape each invariant requires
rather than relying on assume() filtering, which would defeat
Hypothesis when the satisfying region is small.
"""

from __future__ import annotations

from decimal import Decimal

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from bondfoundry_policy import (
    ActorContext,
    Allow,
    Deny,
    OpContext,
    PolicyConfig,
    PolicyReason,
    RequireDualHumanApproval,
    RequireHumanApproval,
    Tier,
    evaluate,
)
from bondfoundry_policy.clauses import default_clauses

_KINDS = ["human", "llm", "engine"]
_NON_HUMAN_KINDS = ["llm", "engine"]
_ROLES = [None, "viewer", "trader", "manager"]
_TIERS = [Tier.T0, Tier.T1, Tier.T2, Tier.T3]
_ALL_TOOLS = ["price_bond", "create_trade", "delete_instrument", "purge_trades", "list_trades"]
_BLOCKED = {"delete_instrument", "purge_trades"}
_UNBLOCKED = ["price_bond", "create_trade", "list_trades"]


def _cfg(materiality: int = 1_000_000) -> PolicyConfig:
    return PolicyConfig(
        materiality_usd=Decimal(materiality),
        require_rationale_above_usd=Decimal("250000"),
        llm_blocked_tools=frozenset(_BLOCKED),
        portfolio_materiality_overrides={},
        portfolio_rationale_overrides={},
        portfolio_llm_blocked_tools={},
        clauses=default_clauses(),
    )


def _make_op(
    tier: Tier, tool: str, notional: int, portfolio: str | None = "demo:treasury"
) -> OpContext:
    return OpContext(
        tool=tool,
        tier=tier,
        portfolio_id=portfolio,
        notional_usd=Decimal(notional),
        is_destructive=(tier is Tier.T3),
    )


def _make_actor(kind: str, role: str | None) -> ActorContext:
    return ActorContext(id=f"{kind}:test", kind=kind, tenant_id="demo", role_for_portfolio=role)


# ---- focused strategies (each produces ready-to-evaluate triples) ----


@st.composite
def t0_inputs(draw: st.DrawFn) -> tuple[OpContext, ActorContext, str | None]:
    kind = draw(st.sampled_from(_KINDS))
    role = draw(st.sampled_from(_ROLES))
    notional = draw(st.integers(min_value=0, max_value=10_000_000))
    rationale = draw(st.one_of(st.none(), st.just("ok")))
    return _make_op(Tier.T0, "price_bond", notional), _make_actor(kind, role), rationale


@st.composite
def t3_non_human(draw: st.DrawFn) -> tuple[OpContext, ActorContext, str | None]:
    kind = draw(st.sampled_from(_NON_HUMAN_KINDS))
    role = draw(st.sampled_from(_ROLES))
    tool = draw(st.sampled_from(_ALL_TOOLS))
    notional = draw(st.integers(min_value=0, max_value=10_000_000))
    rationale = draw(st.one_of(st.none(), st.just("ok")))
    return _make_op(Tier.T3, tool, notional), _make_actor(kind, role), rationale


@st.composite
def t3_human_manager_no_rationale(
    draw: st.DrawFn,
) -> tuple[OpContext, ActorContext, str | None]:
    tool = draw(st.sampled_from(_ALL_TOOLS))
    notional = draw(st.integers(min_value=0, max_value=10_000_000))
    rationale = draw(st.sampled_from([None, "", "   "]))
    return _make_op(Tier.T3, tool, notional), _make_actor("human", "manager"), rationale


@st.composite
def t2_llm_above_materiality(
    draw: st.DrawFn,
) -> tuple[OpContext, ActorContext, str | None]:
    role = draw(st.sampled_from(["trader", "manager"]))
    tool = draw(st.sampled_from(_UNBLOCKED))
    notional = draw(st.integers(min_value=1_000_001, max_value=10_000_000))
    rationale = draw(st.one_of(st.none(), st.just("ok")))
    return _make_op(Tier.T2, tool, notional), _make_actor("llm", role), rationale


@st.composite
def blocked_tool_for_llm(
    draw: st.DrawFn,
) -> tuple[OpContext, ActorContext, str | None]:
    tier = draw(st.sampled_from([Tier.T1, Tier.T2, Tier.T3]))
    role = draw(st.sampled_from(["trader", "manager"]))
    tool = draw(st.sampled_from(sorted(_BLOCKED)))
    notional = draw(st.integers(min_value=0, max_value=10_000_000))
    rationale = draw(st.one_of(st.none(), st.just("ok")))
    return _make_op(tier, tool, notional), _make_actor("llm", role), rationale


@st.composite
def insufficient_role_writes(
    draw: st.DrawFn,
) -> tuple[OpContext, ActorContext, str | None]:
    tier = draw(st.sampled_from([Tier.T1, Tier.T2, Tier.T3]))
    kind = draw(st.sampled_from(["human", "engine"]))  # llm path checks blocked tools first
    tool = draw(st.sampled_from(_UNBLOCKED))
    notional = draw(st.integers(min_value=0, max_value=10_000_000))
    rationale = draw(st.one_of(st.none(), st.just("ok")))
    return _make_op(tier, tool, notional), _make_actor(kind, None), rationale


@st.composite
def t2_human_above_materiality_no_rationale(
    draw: st.DrawFn,
) -> tuple[OpContext, ActorContext, str | None]:
    role = draw(st.sampled_from(["trader", "manager"]))
    tool = draw(st.sampled_from(_UNBLOCKED))
    notional = draw(st.integers(min_value=1_000_001, max_value=10_000_000))
    rationale = draw(st.sampled_from([None, "", "   "]))
    return _make_op(Tier.T2, tool, notional), _make_actor("human", role), rationale


@st.composite
def any_input(draw: st.DrawFn) -> tuple[OpContext, ActorContext, str | None]:
    tier = draw(st.sampled_from(_TIERS))
    kind = draw(st.sampled_from(_KINDS))
    role = draw(st.sampled_from(_ROLES))
    tool = draw(st.sampled_from(_ALL_TOOLS))
    notional = draw(st.integers(min_value=0, max_value=10_000_000))
    rationale = draw(st.one_of(st.none(), st.just("approved per IC memo")))
    return _make_op(tier, tool, notional), _make_actor(kind, role), rationale


# ---- properties --------------------------------------------------------


_SETTINGS = settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])


@_SETTINGS
@given(t0_inputs())
def test_t0_always_allows(inputs: tuple[OpContext, ActorContext, str | None]) -> None:
    """T0 reads are unconditionally allowed once auth has resolved the actor."""
    op, actor, rationale = inputs
    assert isinstance(evaluate(op=op, actor=actor, rationale=rationale, config=_cfg()), Allow)


@_SETTINGS
@given(t3_non_human())
def test_destructive_never_auto_allowed_for_non_human(
    inputs: tuple[OpContext, ActorContext, str | None],
) -> None:
    """T3 destructive ops must never reach Allow or RequireDualHumanApproval for llm/engine actors."""
    op, actor, rationale = inputs
    decision = evaluate(op=op, actor=actor, rationale=rationale, config=_cfg())
    assert not isinstance(decision, (Allow, RequireDualHumanApproval))
    assert isinstance(decision, Deny)
    assert decision.clause.reason in (
        PolicyReason.LLM_BLOCKED_TOOL,
        PolicyReason.INSUFFICIENT_ROLE,
        PolicyReason.DESTRUCTIVE_REQUIRES_HUMAN,
    )


@_SETTINGS
@given(t3_human_manager_no_rationale())
def test_t3_human_without_rationale_is_denied(
    inputs: tuple[OpContext, ActorContext, str | None],
) -> None:
    """T3 + human manager + no rationale must Deny with MISSING_RATIONALE."""
    op, actor, rationale = inputs
    decision = evaluate(op=op, actor=actor, rationale=rationale, config=_cfg())
    assert isinstance(decision, Deny)
    assert decision.clause.reason is PolicyReason.MISSING_RATIONALE


@_SETTINGS
@given(t2_llm_above_materiality())
def test_above_materiality_llm_never_allowed(
    inputs: tuple[OpContext, ActorContext, str | None],
) -> None:
    """T2 LLM above materiality must RequireHumanApproval — never Allow."""
    op, actor, rationale = inputs
    decision = evaluate(op=op, actor=actor, rationale=rationale, config=_cfg())
    assert isinstance(decision, RequireHumanApproval)


@_SETTINGS
@given(blocked_tool_for_llm())
def test_blocked_tool_for_llm_always_denied(
    inputs: tuple[OpContext, ActorContext, str | None],
) -> None:
    """LLM-blocked tools must Deny for LLM actors regardless of tier or notional."""
    op, actor, rationale = inputs
    decision = evaluate(op=op, actor=actor, rationale=rationale, config=_cfg())
    assert isinstance(decision, Deny)
    assert decision.clause.reason is PolicyReason.LLM_BLOCKED_TOOL


@_SETTINGS
@given(insufficient_role_writes())
def test_insufficient_role_blocks_writes(
    inputs: tuple[OpContext, ActorContext, str | None],
) -> None:
    """T1+/T2+/T3 with role None must Deny INSUFFICIENT_ROLE."""
    op, actor, rationale = inputs
    decision = evaluate(op=op, actor=actor, rationale=rationale, config=_cfg())
    assert isinstance(decision, Deny)
    assert decision.clause.reason is PolicyReason.INSUFFICIENT_ROLE


@_SETTINGS
@given(t2_human_above_materiality_no_rationale())
def test_t2_human_above_materiality_requires_rationale(
    inputs: tuple[OpContext, ActorContext, str | None],
) -> None:
    """T2 human above materiality + missing rationale must Deny MISSING_RATIONALE."""
    op, actor, rationale = inputs
    decision = evaluate(op=op, actor=actor, rationale=rationale, config=_cfg())
    assert isinstance(decision, Deny)
    assert decision.clause.reason is PolicyReason.MISSING_RATIONALE


@_SETTINGS
@given(any_input())
def test_no_decision_lies_outside_known_variants(
    inputs: tuple[OpContext, ActorContext, str | None],
) -> None:
    """evaluate must always return one of the four documented variants."""
    op, actor, rationale = inputs
    decision = evaluate(op=op, actor=actor, rationale=rationale, config=_cfg())
    assert isinstance(
        decision, (Allow, Deny, RequireHumanApproval, RequireDualHumanApproval)
    )

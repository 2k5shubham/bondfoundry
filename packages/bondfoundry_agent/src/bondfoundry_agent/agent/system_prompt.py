"""Skill loader: substitutes verbatim policy text into bond_quant_analyst.md.

The skill file is the canonical agent-role definition. It contains
``{INJECTED_AT_LOAD: policy.X}`` placeholders we substitute at startup
with the verbatim values from the parsed ``PolicyConfig``. If a
placeholder fails to resolve, startup fails — we never ship a system
prompt with stale or missing rule text.
"""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

from bondfoundry_policy import PolicyConfig, PolicyReason

SKILL_FILE = (
    Path(__file__).resolve().parent.parent / "skills" / "bond_quant_analyst.md"
)

_PLACEHOLDER_RE = re.compile(r"\{INJECTED_AT_LOAD:\s*policy\.(\w+)\}")


def _render_tier_policy(config: PolicyConfig) -> str:
    return (
        "- **T0 read-only** — always allowed once authenticated.\n"
        "- **T1 reversible writes** — allowed for trader/manager roles + LLM, "
        "audited.\n"
        f"- **T2 above-materiality** — auto-confirmed below "
        f"${config.materiality_usd:,.0f}; routes to HITL above. Humans must "
        f"capture a rationale above ${config.require_rationale_above_usd:,.0f}.\n"
        "- **T3 destructive** — manager-only; dual-HITL required; LLM and "
        "engine actors denied outright."
    )


def _render_materiality(config: PolicyConfig, portfolio_id: str | None) -> str:
    if portfolio_id and portfolio_id in config.portfolio_materiality_overrides:
        override = config.portfolio_materiality_overrides[portfolio_id]
        return (
            f"Portfolio override for `{portfolio_id}`: "
            f"materiality ${override:,.0f} (vs global ${config.materiality_usd:,.0f})."
        )
    return f"Global default: materiality ${config.materiality_usd:,.0f}."


def _render_hard_rules(config: PolicyConfig) -> str:
    rules: list[str] = []
    for reason in (
        PolicyReason.SOD_SAME_ACTOR,
        PolicyReason.MATERIALITY_OVER_THRESHOLD,
        PolicyReason.DESTRUCTIVE_REQUIRES_DUAL_HITL,
        PolicyReason.LLM_BLOCKED_TOOL,
        PolicyReason.MISSING_RATIONALE,
    ):
        clause = config.clauses.get(reason)
        if clause:
            rules.append(
                f"- **{reason.value}** — {clause.rule_text}\n"
                f"  _source: {clause.rule_source}_"
            )
    return "\n".join(rules)


def render_system_prompt(
    config: PolicyConfig,
    *,
    portfolio_id: str | None = None,
    skill_file: Path | None = None,
) -> str:
    """Read the skill file and substitute placeholders. Returns the final prompt."""
    path = skill_file or SKILL_FILE
    text = path.read_text(encoding="utf-8")

    handlers = {
        "tier_policy": lambda: _render_tier_policy(config),
        "materiality_threshold": lambda: _render_materiality(config, portfolio_id),
        "hard_rules": lambda: _render_hard_rules(config),
    }
    unresolved: list[str] = []

    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        handler = handlers.get(name)
        if handler is None:
            unresolved.append(name)
            return match.group(0)
        return handler()

    rendered = _PLACEHOLDER_RE.sub(repl, text)
    if unresolved:
        raise ValueError(
            "bond_quant_analyst.md references unknown placeholders: "
            + ", ".join(unresolved)
        )
    leftover = _PLACEHOLDER_RE.findall(rendered)
    if leftover:
        raise ValueError(
            f"bond_quant_analyst.md still contains unresolved placeholders: {leftover}"
        )
    return rendered

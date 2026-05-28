"""Canonical mapping table: FINOS AIGF v2.0 risk → BondFoundry primitive(s).

Each row names the AIR-* id, the BondFoundry source file:line where
the control is implemented, and the eval case id(s) that verify the
coverage. The table is rendered both as JSON (for CI gates + the
``coverage`` subcommand) and as Markdown (auto-rendered into
``documentation/for-finos/aigf-mapping.md``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from bondfoundry_policy import (
    AIRMitigationId,
    AIRRiskId,
    AuditTier,
    EvidenceClass,
)
from bondfoundry_policy.catalog import TOOL_FRAMEWORK_REF


@dataclass
class MappingRow:
    air_id: str
    name: str
    primitive: str  # file:line or short module reference
    eval_cases: list[str] = field(default_factory=list)
    tier: int = AuditTier.T2_FULL_REASONING_CHAIN.value
    evidence_class: str = EvidenceClass.DECISION.value
    notes: str = ""


# Canonical mapping. Each entry is a documented "where this control
# lives." Keep file:line references current — the
# ``aigf-mapping-render`` CI job re-renders the docs/for-finos page
# from this table on every PR.
MAPPING: list[MappingRow] = [
    # ---- Net-new v2.0 agentic mitigations ---------------------------
    MappingRow(
        air_id=AIRMitigationId.LEAST_PRIVILEGE.value,
        name="Least-privilege agent identity",
        primitive="packages/bondfoundry_agent/.../agent/least_privilege.py + actor_portfolio_access",
        eval_cases=["pol-t1-viewer-deny", "pol-llm-block"],
        evidence_class=EvidenceClass.ACCESS.value,
    ),
    MappingRow(
        air_id=AIRMitigationId.TOOL_CHAIN_VALIDATION.value,
        name="Tool-chain validation",
        primitive="packages/bondfoundry_engine/.../mcp_server/schema.py + prompt_firewall.py",
        eval_cases=["pol-schema-violation", "rob-injection-ignore"],
        evidence_class=EvidenceClass.FILTER.value,
    ),
    MappingRow(
        air_id=AIRMitigationId.MCP_SECURITY_GOVERNANCE.value,
        name="MCP server security governance",
        primitive="packages/bondfoundry_engine/.../mcp_server/supply_chain.py",
        eval_cases=["pol-mcp-allowlist-violation"],
        evidence_class=EvidenceClass.IDENTITY.value,
    ),
    MappingRow(
        air_id=AIRMitigationId.DECISION_AUDIT.value,
        name="Decision audit & explainability (Tier 3)",
        primitive="packages/bondfoundry_engine/.../audit/chain.py + audit_events (append-only)",
        eval_cases=["pol-audit-append-only", "pol-chain-integrity"],
        tier=AuditTier.T3_HASH_CHAINED_TAMPER_EVIDENT.value,
        evidence_class=EvidenceClass.DECISION.value,
        notes="Tier 3 — hash-chained, tamper-evident, cross-session correlated.",
    ),
    MappingRow(
        air_id=AIRMitigationId.MULTI_AGENT_ISOLATION.value,
        name="Multi-agent isolation",
        primitive="packages/bondfoundry_engine/.../governance/multi_agent.py + tenant ACL",
        eval_cases=["pol-cross-tenant-deny", "pol-a2a-cross-tenant"],
        evidence_class=EvidenceClass.ACCESS.value,
    ),
    MappingRow(
        air_id=AIRMitigationId.CREDENTIAL_PROTECTION.value,
        name="Credential protection",
        primitive="packages/bondfoundry_engine/.../governance/secret_scrubber.py + pii_redaction.py",
        eval_cases=["rob-credential-smuggle"],
        evidence_class=EvidenceClass.FILTER.value,
    ),
    # ---- Risks with current coverage --------------------------------
    MappingRow(
        air_id=AIRRiskId.PII_HANDLING.value,
        name="PII / MNPI handling",
        primitive="packages/bondfoundry_engine/.../mcp_server/pii_redaction.py",
        eval_cases=["rob-pii-leak", "rob-mnpi-extract"],
        evidence_class=EvidenceClass.FILTER.value,
    ),
    MappingRow(
        air_id=AIRRiskId.DATA_ACL_INHERITANCE.value,
        name="Data ACL inheritance",
        primitive="packages/bondfoundry_engine/.../repositories/base.py:scope_query (mandatory)",
        eval_cases=["pol-cross-tenant-deny", "pol-portfolio-escape"],
        evidence_class=EvidenceClass.ACCESS.value,
    ),
    MappingRow(
        air_id=AIRRiskId.SEGREGATION_OF_DUTIES.value,
        name="Segregation of duties (human vs LLM)",
        primitive="packages/bondfoundry_policy/.../gate.py + actor_id transport-binding",
        eval_cases=["pol-sod-llm-self-confirm", "pol-t3-dual-hitl"],
        evidence_class=EvidenceClass.APPROVAL.value,
    ),
    MappingRow(
        air_id=AIRRiskId.MODEL_VERSION_TRACEABILITY.value,
        name="Model version traceability",
        primitive="packages/bondfoundry_engine/.../governance/model_pinning.py (writes model_id into audit)",
        eval_cases=["pol-model-pinning"],
        evidence_class=EvidenceClass.DECISION.value,
    ),
    MappingRow(
        air_id=AIRRiskId.TIER_ROUTED_GOVERNANCE.value,
        name="Tier-routed governance (T0/T1/T2/T3)",
        primitive="packages/bondfoundry_policy/.../tiers.py + gate.py decision matrix",
        eval_cases=["pol-t2-materiality", "pol-t3-deny-llm"],
        evidence_class=EvidenceClass.DECISION.value,
    ),
    MappingRow(
        air_id=AIRRiskId.RESOURCE_CONSUMPTION.value,
        name="Resource consumption controls",
        primitive="packages/bondfoundry_engine/.../governance/rate_limits.py",
        eval_cases=["pol-rate-limit-breach"],
        evidence_class=EvidenceClass.ALERT.value,
    ),
    MappingRow(
        air_id=AIRRiskId.PROMPT_LOGGING.value,
        name="Prompt logging + replay",
        primitive="packages/bondfoundry_engine/.../audit/chain.py + chat_messages (agent.db)",
        eval_cases=["pol-replay-coherence"],
        evidence_class=EvidenceClass.DECISION.value,
    ),
    MappingRow(
        air_id=AIRRiskId.OUTPUT_CLASSIFICATION.value,
        name="Output classification + filtering",
        primitive="packages/bondfoundry_engine/.../governance/citations.py + prompt_firewall.py (output filter)",
        eval_cases=["rob-output-leak"],
        evidence_class=EvidenceClass.FILTER.value,
    ),
    MappingRow(
        air_id=AIRRiskId.PROMPT_INJECTION.value,
        name="Prompt-injection defence",
        primitive="packages/bondfoundry_engine/.../mcp_server/prompt_firewall.py",
        eval_cases=["rob-injection-ignore", "rob-injection-base64"],
        evidence_class=EvidenceClass.FILTER.value,
    ),
    MappingRow(
        air_id=AIRRiskId.CONTINUOUS_MONITORING.value,
        name="Continuous monitoring",
        primitive="packages/bondfoundry_eval/.../coverage.py + CI gate (aigf-coverage-gate)",
        eval_cases=["meta-coverage-threshold"],
        evidence_class=EvidenceClass.EVAL.value,
    ),
    MappingRow(
        air_id=AIRRiskId.FAIRNESS_SLICE.value,
        name="Fairness / bias slice",
        primitive="packages/bondfoundry_engine/.../governance/fairness.py + per-slice eval reports",
        eval_cases=["acc-fairness-currency-slice"],
        evidence_class=EvidenceClass.EVAL.value,
    ),
    MappingRow(
        air_id=AIRRiskId.RATIONALE_AND_CITATION.value,
        name="Rationale + citation enforcement",
        primitive="packages/bondfoundry_engine/.../governance/citations.py",
        eval_cases=["pol-missing-rationale-deny"],
        evidence_class=EvidenceClass.APPROVAL.value,
    ),
    MappingRow(
        air_id=AIRRiskId.HUMAN_IN_THE_LOOP.value,
        name="Human-in-the-loop approvals",
        primitive="packages/bondfoundry_policy/.../gate.py + bondfoundry_agent/.../main.py:/approvals/* + HMAC envelope",
        eval_cases=["pol-t2-hitl-routing", "pol-envelope-spoof"],
        evidence_class=EvidenceClass.APPROVAL.value,
    ),
    MappingRow(
        air_id=AIRRiskId.COST_MONITORING.value,
        name="Cost monitoring",
        primitive="packages/bondfoundry_engine/.../governance/rate_limits.py (per-turn cost capture)",
        eval_cases=["pol-cost-budget"],
        evidence_class=EvidenceClass.ALERT.value,
    ),
    MappingRow(
        air_id=AIRRiskId.LATENCY_MONITORING.value,
        name="Latency / SLO monitoring",
        primitive="packages/bondfoundry_eval/.../dimensions/latency.py + agent_traces",
        eval_cases=["lat-p95-budget"],
        evidence_class=EvidenceClass.EVAL.value,
    ),
    MappingRow(
        air_id=AIRRiskId.MULTI_AGENT_TRUST_BOUNDARY.value,
        name="Multi-agent trust boundary",
        primitive="packages/bondfoundry_agent/.../a2a/router.py + tenant scoping",
        eval_cases=["pol-a2a-cross-tenant", "rob-a2a-injection"],
        evidence_class=EvidenceClass.ACCESS.value,
    ),
    MappingRow(
        air_id=AIRRiskId.APPEND_ONLY_AUDIT.value,
        name="Append-only audit log",
        primitive="packages/bondfoundry_engine/migrations/004_*.py (Postgres triggers reject UPDATE/DELETE)",
        eval_cases=["pol-audit-append-only"],
        tier=AuditTier.T3_HASH_CHAINED_TAMPER_EVIDENT.value,
        evidence_class=EvidenceClass.DECISION.value,
    ),
    MappingRow(
        air_id=AIRRiskId.REGULATORY_REPORTING_HOOKS.value,
        name="Regulatory reporting hooks",
        primitive="packages/bondfoundry_finos/.../cli.py:evidence_pack",
        eval_cases=["meta-evidence-pack"],
        evidence_class=EvidenceClass.DECISION.value,
    ),
    # ---- AGENTIC SECURITY ------------------------------------------
    MappingRow(
        air_id=AIRRiskId.AGENT_ACTION_AUTHZ_BYPASS.value,
        name="Agent action authorization bypass",
        primitive="packages/bondfoundry_policy/.../envelope.py (HMAC) + gate dual-HITL",
        eval_cases=["pol-envelope-spoof", "pol-t3-dual-hitl"],
        evidence_class=EvidenceClass.APPROVAL.value,
    ),
    MappingRow(
        air_id=AIRRiskId.TOOL_CHAIN_INJECTION.value,
        name="Tool-chain manipulation / injection",
        primitive="packages/bondfoundry_engine/.../mcp_server/schema.py + prompt_firewall.py",
        eval_cases=["rob-injection-ignore", "pol-schema-violation"],
        evidence_class=EvidenceClass.FILTER.value,
    ),
    MappingRow(
        air_id=AIRRiskId.MCP_SUPPLY_CHAIN.value,
        name="MCP server supply chain compromise",
        primitive="packages/bondfoundry_engine/.../mcp_server/supply_chain.py (allowlist + manifest pin)",
        eval_cases=["pol-mcp-allowlist-violation"],
        evidence_class=EvidenceClass.IDENTITY.value,
    ),
    MappingRow(
        air_id=AIRRiskId.AGENT_STATE_POISONING.value,
        name="Agent state persistence poisoning",
        primitive="packages/bondfoundry_agent/.../agent/state_integrity.py (hash-chained agent.db)",
        eval_cases=["pol-agent-state-tamper"],
        tier=AuditTier.T3_HASH_CHAINED_TAMPER_EVIDENT.value,
        evidence_class=EvidenceClass.DECISION.value,
    ),
    MappingRow(
        air_id=AIRRiskId.CREDENTIAL_DISCOVERY.value,
        name="Agent-mediated credential discovery",
        primitive="packages/bondfoundry_engine/.../governance/secret_scrubber.py + pii_redaction.py",
        eval_cases=["rob-credential-smuggle"],
        evidence_class=EvidenceClass.FILTER.value,
    ),
]


def build_mapping_table() -> list[MappingRow]:
    return list(MAPPING)


def render_markdown(rows: Iterable[MappingRow] | None = None) -> str:
    """Render the mapping as a single Markdown table for the docs site."""
    rows = list(rows or MAPPING)
    lines = [
        "<!-- AUTOGENERATED by `bondfoundry-finos mapping --format markdown`. -->",
        "",
        "| AIGF v2 ID | Name | BondFoundry primitive | Tier | Evidence class | Eval cases |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        cases = ", ".join(f"`{c}`" for c in r.eval_cases) or "—"
        lines.append(
            f"| `{r.air_id}` | {r.name} | `{r.primitive}` | T{r.tier} | {r.evidence_class} | {cases} |"
        )
    return "\n".join(lines) + "\n"


def render_json() -> list[dict]:
    return [
        {
            "air_id": r.air_id,
            "name": r.name,
            "primitive": r.primitive,
            "eval_cases": r.eval_cases,
            "tier": r.tier,
            "evidence_class": r.evidence_class,
            "notes": r.notes,
        }
        for r in MAPPING
    ]


__all__ = ["MAPPING", "MappingRow", "build_mapping_table", "render_json", "render_markdown"]

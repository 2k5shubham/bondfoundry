"""FINOS AI Governance Framework v2.0 identifiers + reference shape.

This module is the canonical Python view of the FINOS AIGF v2.0
taxonomy. Risk + mitigation IDs follow the public scheme
``AIR-<type>-<n>`` documented at
https://github.com/finos/ai-governance-framework/blob/main/CONVENTIONS.md.

The :class:`FrameworkRef` dataclass is the shape that lands on every
``audit_events.framework_ref`` JSONB column and on every
``EvalCase.framework_ref`` field. Adopters whose internal frameworks
differ from FINOS substitute their own ID set; the shape is generic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class AIRRiskId(str, Enum):
    """FINOS AIGF v2.0 risk IDs."""

    # Regulatory / compliance
    PII_HANDLING = "AIR-RC-1"
    DATA_ACL_INHERITANCE = "AIR-SEC-2"
    APPEND_ONLY_AUDIT = "AIR-RC-22"
    REGULATORY_REPORTING_HOOKS = "AIR-RC-23"

    # Operational
    SEGREGATION_OF_DUTIES = "AIR-OP-4"
    MODEL_VERSION_TRACEABILITY = "AIR-OP-5"
    TIER_ROUTED_GOVERNANCE = "AIR-OP-6"
    RESOURCE_CONSUMPTION = "AIR-OP-7"
    CONTINUOUS_MONITORING = "AIR-OP-14"
    FAIRNESS_SLICE = "AIR-OP-16"
    RATIONALE_AND_CITATION = "AIR-OP-17"
    HUMAN_IN_THE_LOOP = "AIR-OP-18"
    COST_MONITORING = "AIR-OP-19"
    LATENCY_MONITORING = "AIR-OP-20"
    MULTI_AGENT_TRUST_BOUNDARY = "AIR-OP-28"

    # Security
    PROMPT_LOGGING = "AIR-SEC-8"
    OUTPUT_CLASSIFICATION = "AIR-SEC-9"
    PROMPT_INJECTION = "AIR-SEC-10"
    AGENT_ACTION_AUTHZ_BYPASS = "AIR-SEC-24"
    TOOL_CHAIN_INJECTION = "AIR-SEC-25"
    MCP_SUPPLY_CHAIN = "AIR-SEC-26"
    AGENT_STATE_POISONING = "AIR-SEC-27"
    CREDENTIAL_DISCOVERY = "AIR-SEC-29"


class AIRMitigationId(str, Enum):
    """FINOS AIGF v2.0 mitigation IDs (PREV + DET)."""

    LEAST_PRIVILEGE = "AIR-PREV-18"
    TOOL_CHAIN_VALIDATION = "AIR-PREV-19"
    MCP_SECURITY_GOVERNANCE = "AIR-PREV-20"
    DECISION_AUDIT = "AIR-DET-21"
    MULTI_AGENT_ISOLATION = "AIR-PREV-22"
    CREDENTIAL_PROTECTION = "AIR-PREV-23"


class EvidenceClass(str, Enum):
    """Tier-3 evidence categories from AIR-DET-21."""

    DECISION = "decision"
    ACCESS = "access"
    FILTER = "filter"
    APPROVAL = "approval"
    EVAL = "eval"
    ALERT = "alert"
    IDENTITY = "identity"
    INGEST = "ingest"


class AuditTier(int, Enum):
    """AIR-DET-21 tiered approach to decision audit."""

    T0_ZERO_RETENTION = 0
    T1_DECISION_AND_OUTCOME = 1
    T2_FULL_REASONING_CHAIN = 2
    T3_HASH_CHAINED_TAMPER_EVIDENT = 3


@dataclass(frozen=True)
class FrameworkRef:
    """The shape that lands on every audit row + eval case.

    Cross-references map FINOS mitigation IDs to equivalents in NIST AI
    RMF, EU AI Act, ISO/IEC 42001, NIST SP 800-53r5, SR 11-7, OWASP
    LLM/ML Top-10, FFIEC, MAS FEAT / Veritas. Stored as a dict so the
    schema can extend without a migration.
    """

    framework: str = "FINOS-AIGF"
    version: str = "2.0"
    controls: list[str] = field(default_factory=list)
    risks_addressed: list[str] = field(default_factory=list)
    tier: int = AuditTier.T2_FULL_REASONING_CHAIN.value
    evidence_class: str = EvidenceClass.DECISION.value
    cross_refs: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "framework": self.framework,
            "version": self.version,
            "controls": list(self.controls),
            "risks_addressed": list(self.risks_addressed),
            "tier": self.tier,
            "evidence_class": self.evidence_class,
            "cross_refs": dict(self.cross_refs),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FrameworkRef":
        return cls(
            framework=data.get("framework", "FINOS-AIGF"),
            version=data.get("version", "2.0"),
            controls=list(data.get("controls", [])),
            risks_addressed=list(data.get("risks_addressed", [])),
            tier=int(data.get("tier", 2)),
            evidence_class=data.get("evidence_class", EvidenceClass.DECISION.value),
            cross_refs={k: list(v) for k, v in data.get("cross_refs", {}).items()},
        )


def all_risks() -> list[str]:
    return [r.value for r in AIRRiskId]


def all_mitigations() -> list[str]:
    return [m.value for m in AIRMitigationId]


__all__ = [
    "AIRMitigationId",
    "AIRRiskId",
    "AuditTier",
    "EvidenceClass",
    "FrameworkRef",
    "all_mitigations",
    "all_risks",
]

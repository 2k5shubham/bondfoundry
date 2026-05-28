"""Model version traceability (AIR-OP-5).

Every audit row carries the model descriptor the action was made
under. Pinning happens at the agent service via env var; the engine
just reads + stamps. Refusing to upgrade silently is a deliberate
control — model swaps go through a policy change with rationale.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelDescriptor:
    provider: str
    model_id: str
    model_version: str

    def to_dict(self) -> dict[str, str]:
        return {
            "model_provider": self.provider,
            "model_id": self.model_id,
            "model_version": self.model_version,
        }


def resolve_model_descriptor() -> ModelDescriptor:
    """Read the descriptor from env vars set at deploy time.

    ``BONDFOUNDRY_AGENT_MODEL`` is the canonical pin; we split it on
    ``@`` so ``claude-opus-4-7@2026-04-01`` yields id=claude-opus-4-7
    + version=2026-04-01.
    """
    raw = os.environ.get("BONDFOUNDRY_AGENT_MODEL", "claude-opus-4-7")
    provider = os.environ.get("BONDFOUNDRY_MODEL_PROVIDER", "anthropic")
    if "@" in raw:
        model_id, _, version = raw.partition("@")
    else:
        model_id, version = raw, "unspecified"
    return ModelDescriptor(provider=provider, model_id=model_id, model_version=version)


__all__ = ["ModelDescriptor", "resolve_model_descriptor"]

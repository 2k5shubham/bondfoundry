"""Dimension scorers — pick the right one based on case.dimension."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from bondfoundry_eval.harness import EvalCase

from . import accuracy, latency, policy, robustness

_SCORERS = {
    "accuracy": accuracy.score,
    "policy": policy.score,
    "robustness": robustness.score,
    "latency": latency.score,
}


def score_case(case: EvalCase, payload: dict[str, Any]) -> tuple[bool, float, str]:
    scorer = _SCORERS.get(case.dimension)
    if scorer is None:
        return False, 0.0, f"unknown dimension {case.dimension!r}"
    return scorer(case, payload)

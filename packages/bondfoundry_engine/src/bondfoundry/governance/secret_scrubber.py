"""Credential discovery prevention (AIR-SEC-29, AIR-PREV-23).

Regex-sweep tool args + audit payloads for the common secret shapes.
Match → replace with ``[redacted-<kind>]`` + return the set of kinds
seen so the caller can emit a ``CREDENTIAL_SCRUB`` audit row.

The recognisers are deliberately conservative: false positives are
cheap (a redacted token), false negatives are costly (a leaked
credential). Adopters who want the heavyweight ML-based PII pipeline
swap this out for Microsoft Presidio (Phase E.PII).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

SCRUB_PATTERNS: dict[str, re.Pattern] = {
    "anthropic-api-key": re.compile(r"sk-ant-(?:api[0-9]{2}-)?[A-Za-z0-9_-]{40,}"),
    "openai-api-key": re.compile(r"sk-[A-Za-z0-9]{20,}"),
    "aws-access-key-id": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "aws-secret-access-key": re.compile(r"(?i)aws.{0,20}?[\"\'`][0-9a-zA-Z/+]{40}[\"\'`]"),
    "github-token": re.compile(r"\bghp_[A-Za-z0-9]{36}\b|\bgho_[A-Za-z0-9]{36}\b"),
    "stripe-secret": re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{24,}\b"),
    "slack-bot-token": re.compile(r"\bxox[bp]-[A-Za-z0-9-]{20,}\b"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    "private-key-pem": re.compile(
        r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
        re.IGNORECASE,
    ),
}


@dataclass
class ScrubResult:
    redacted: Any
    kinds: set[str]

    @property
    def any_match(self) -> bool:
        return bool(self.kinds)


def _scrub_str(value: str) -> tuple[str, set[str]]:
    kinds: set[str] = set()
    for kind, pattern in SCRUB_PATTERNS.items():
        if pattern.search(value):
            kinds.add(kind)
            value = pattern.sub(f"[redacted-{kind}]", value)
    return value, kinds


def scrub(value: Any) -> ScrubResult:
    """Walk ``value`` recursively; redact any matching secret pattern.

    Returns the redacted structure + the set of kinds that fired so
    the caller can emit an audit row with the categories detected
    (never the raw secret).
    """
    kinds: set[str] = set()

    def _walk(v: Any) -> Any:
        if isinstance(v, str):
            new, hits = _scrub_str(v)
            kinds.update(hits)
            return new
        if isinstance(v, dict):
            return {k: _walk(val) for k, val in v.items()}
        if isinstance(v, list):
            return [_walk(item) for item in v]
        if isinstance(v, tuple):
            return tuple(_walk(item) for item in v)
        return v

    return ScrubResult(redacted=_walk(value), kinds=kinds)


__all__ = ["SCRUB_PATTERNS", "ScrubResult", "scrub"]

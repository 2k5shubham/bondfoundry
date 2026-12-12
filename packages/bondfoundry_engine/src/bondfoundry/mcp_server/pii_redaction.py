"""PII / MNPI redaction at the MCP boundary (AIR-RC-1).

Lightweight regex-based recognisers for the buy-side context (ISIN,
CUSIP, IBAN, SSN, email, phone, account numbers). Adopters who need
the heavy ML-backed pipeline plug in Microsoft Presidio via the
``redactor`` factory hook.

Per-tenant opt-out via ``BONDFOUNDRY_PII_REDACTION=off`` for
compliance flows that explicitly require raw retention.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol


class Redactor(Protocol):
    def redact(self, value: Any) -> tuple[Any, set[str]]: ...


_PATTERNS: dict[str, re.Pattern] = {
    "isin": re.compile(r"\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b"),
    "cusip": re.compile(r"\b[0-9A-Z]{8}[0-9]\b"),
    "iban": re.compile(r"\b[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}\b"),
    "ssn": re.compile(r"\b\d{3}-?\d{2}-?\d{4}\b"),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "phone": re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    "account-number": re.compile(r"\b(?:acct|account)[#:]?\s*\d{6,}\b", re.IGNORECASE),
}


@dataclass
class RegexRedactor:
    patterns: dict[str, re.Pattern] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.patterns is None:
            self.patterns = _PATTERNS

    def redact(self, value: Any) -> tuple[Any, set[str]]:
        kinds: set[str] = set()

        def _walk(v: Any) -> Any:
            if isinstance(v, str):
                for kind, pattern in self.patterns.items():
                    if pattern.search(v):
                        kinds.add(kind)
                        v = pattern.sub(f"[pii-{kind}]", v)
                return v
            if isinstance(v, dict):
                return {k: _walk(val) for k, val in v.items()}
            if isinstance(v, list):
                return [_walk(item) for item in v]
            return v

        return _walk(value), kinds


_default_redactor: Redactor = RegexRedactor()


def configure_redactor(factory: Callable[[], Redactor]) -> None:
    """Swap the default redactor — e.g. to plug in Presidio.

    Use at process startup; the agent + engine pick up the change via
    ``default_redactor()``.
    """
    global _default_redactor
    _default_redactor = factory()


def default_redactor() -> Redactor:
    return _default_redactor


def redact(value: Any) -> tuple[Any, set[str]]:
    """Apply the active redactor unless ``BONDFOUNDRY_PII_REDACTION=off``."""
    if os.environ.get("BONDFOUNDRY_PII_REDACTION", "on").lower() == "off":
        return value, set()
    return _default_redactor.redact(value)


__all__ = [
    "Redactor",
    "RegexRedactor",
    "configure_redactor",
    "default_redactor",
    "redact",
]

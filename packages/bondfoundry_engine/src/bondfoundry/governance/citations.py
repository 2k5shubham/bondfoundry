"""Rationale + citation enforcement (AIR-OP-17, AIR-SEC-9).

Above-materiality and destructive tool calls must carry a structured
``rationale`` plus at least one ``citations`` URI that points back at
a ``bondfoundry://`` resource the gate can replay. The check happens
at the MCP tool boundary before ``enforce()`` so the gate sees clean
input.
"""

from __future__ import annotations

from typing import Any


class CitationViolation(ValueError):
    """Raised when a T2/T3 tool call lacks the required rationale + citation."""


def ensure_citations(
    args: dict[str, Any],
    *,
    require_citations: bool = True,
    min_rationale_chars: int = 20,
) -> None:
    """Validate that ``args`` carries a rationale + citations[].

    Citations are URIs the audit log can resolve (e.g. ``bondfoundry://...``).
    Free-text rationales must be at least ``min_rationale_chars`` long so
    auditors aren't reviewing "ok" + ".".
    """
    rationale = args.get("rationale")
    if not isinstance(rationale, str) or len(rationale.strip()) < min_rationale_chars:
        raise CitationViolation(
            f"rationale must be a string of >= {min_rationale_chars} characters"
        )
    if require_citations:
        citations = args.get("citations")
        if not isinstance(citations, list) or not citations:
            raise CitationViolation(
                "citations[] required: list of URIs the audit log can replay"
            )
        for uri in citations:
            if not isinstance(uri, str) or "://" not in uri:
                raise CitationViolation(f"citation {uri!r} is not a URI")


__all__ = ["CitationViolation", "ensure_citations"]

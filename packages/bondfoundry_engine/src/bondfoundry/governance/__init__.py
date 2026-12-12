"""Governance primitives that close the FINOS AIGF v2.0 partial gaps.

Each module here maps to one or more AIR-* ids documented in
``packages/bondfoundry_policy/src/bondfoundry_policy/catalog.py``.
"""

from .citations import CitationViolation, ensure_citations
from .model_pinning import resolve_model_descriptor
from .rate_limits import RateLimitExceeded, TokenBucket
from .secret_scrubber import SCRUB_PATTERNS, scrub

__all__ = [
    "SCRUB_PATTERNS",
    "CitationViolation",
    "RateLimitExceeded",
    "TokenBucket",
    "ensure_citations",
    "resolve_model_descriptor",
    "scrub",
]

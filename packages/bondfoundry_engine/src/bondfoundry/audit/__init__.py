"""Engine-side audit helpers — hash chain + verification + evidence-pack support.

The append-only Postgres triggers (migration 004) plus the row-level
hash chain (migration 008 + this module) deliver AIGF v2.0
AIR-DET-21 Tier 3 (cryptographically tamper-evident).
"""

from .chain import (
    HashChainResult,
    canonical_row_json,
    compute_row_hash,
    insert_chained,
    verify_chain,
)

__all__ = [
    "HashChainResult",
    "canonical_row_json",
    "compute_row_hash",
    "insert_chained",
    "verify_chain",
]

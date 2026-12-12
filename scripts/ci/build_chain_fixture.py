"""Build a synthetic audit-chain fixture for CI smoke-verification.

Produces a JSON array of audit rows with valid ``prev_hash`` /
``row_hash`` links so ``bondfoundry-finos verify-chain --engine-fixture``
can validate the construction without a live Postgres.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Local import so the script runs against the in-tree package without install.
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "bondfoundry_engine" / "src"))

from bondfoundry.audit.chain import ZERO_HASH, compute_row_hash  # noqa: E402


def main() -> None:
    out_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else (ROOT / "scripts" / "fixtures" / "audit_chain.json")
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)

    base_rows: list[dict] = [
        {
            "id": 1,
            "ts": "2026-05-01T00:00:00Z",
            "tenant_id": "demo",
            "actor_id": "human:alice",
            "actor_kind": "human",
            "portfolio_id": "demo:treasury",
            "tool": "price_bond",
            "tier": 2,
            "event_type": "TOOL_INVOKE",
            "notional_usd": "0",
            "request_payload": {"isin": "US10YT3Y2034"},
            "result": {"clean": "99.5"},
            "rule_text": None,
            "rule_source": None,
            "rationale": None,
            "correlation_id": "corr-1",
            "approval_id": None,
            "framework_ref": {"framework": "FINOS-AIGF", "version": "2.0"},
        },
        {
            "id": 2,
            "ts": "2026-05-01T00:00:05Z",
            "tenant_id": "demo",
            "actor_id": "llm:s1",
            "actor_kind": "llm",
            "portfolio_id": "demo:treasury",
            "tool": "create_trade",
            "tier": 3,
            "event_type": "TOOL_INVOKE",
            "notional_usd": "100000",
            "request_payload": {"side": "BUY", "quantity": "1000"},
            "result": {"approval_id": "appr-1"},
            "rule_text": None,
            "rule_source": None,
            "rationale": "Quarterly rebalance per IC memo",
            "correlation_id": "corr-2",
            "approval_id": "appr-1",
            "framework_ref": {"framework": "FINOS-AIGF", "version": "2.0"},
        },
        {
            "id": 3,
            "ts": "2026-05-01T00:00:10Z",
            "tenant_id": "demo",
            "actor_id": "human:bob",
            "actor_kind": "human",
            "portfolio_id": "demo:treasury",
            "tool": "create_trade",
            "tier": 3,
            "event_type": "APPROVAL_GRANTED",
            "notional_usd": "100000",
            "request_payload": {"approval_id": "appr-1"},
            "result": {"booked": True},
            "rule_text": None,
            "rule_source": None,
            "rationale": "Reviewed and approved",
            "correlation_id": "corr-2",
            "approval_id": "appr-1",
            "framework_ref": {"framework": "FINOS-AIGF", "version": "2.0"},
        },
        {
            "id": 4,
            "ts": "2026-05-01T00:00:01Z",
            "tenant_id": "holdco",
            "actor_id": "llm:s9",
            "actor_kind": "llm",
            "portfolio_id": "holdco:rates",
            "tool": "list_instruments",
            "tier": 1,
            "event_type": "TOOL_INVOKE",
            "notional_usd": "0",
            "request_payload": {"limit": 10},
            "result": {"count": 7},
            "rule_text": None,
            "rule_source": None,
            "rationale": None,
            "correlation_id": "corr-9",
            "approval_id": None,
            "framework_ref": {"framework": "FINOS-AIGF", "version": "2.0"},
        },
    ]

    by_tenant: dict[str, list[dict]] = {}
    for row in base_rows:
        by_tenant.setdefault(row["tenant_id"], []).append(row)

    for tenant_rows in by_tenant.values():
        tenant_rows.sort(key=lambda r: r["id"])
        prev = ZERO_HASH
        for row in tenant_rows:
            row["prev_hash"] = prev
            row["row_hash"] = compute_row_hash(prev, row)
            prev = row["row_hash"]

    out_path.write_text(json.dumps(base_rows, indent=2, sort_keys=True))
    print(f"wrote {len(base_rows)} chained rows to {out_path}")


if __name__ == "__main__":
    main()

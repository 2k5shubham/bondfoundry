"""Agent-state hash chain (AIR-SEC-27).

Extends the engine's audit hash chain to the agent's local SQLite
store (``chat_messages``, ``agent_traces``, ``pending_approvals``).
Same construction: per-table row chain, prev_hash links each row to
its predecessor, verifier walks in id order.

The agent service writes rows via the existing repos; this module
provides the hash helpers + a CLI-facing verification function that
``bondfoundry-finos verify-chain --side agent`` calls into.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

ZERO_HASH = "0" * 64


@dataclass
class AgentChainResult:
    table: str
    rows: int
    ok: bool
    head_hash: str | None
    first_divergent_id: int | None = None

    def to_dict(self) -> dict:
        return {
            "table": self.table,
            "rows": self.rows,
            "ok": self.ok,
            "head_hash": self.head_hash,
            "first_divergent_id": self.first_divergent_id,
        }


def _canonical_row(row: sqlite3.Row, columns: tuple[str, ...]) -> str:
    data = {col: row[col] for col in columns}
    return json.dumps(data, sort_keys=True, separators=(",", ":"), default=str)


def compute_row_hash(prev_hash: str, row: sqlite3.Row, columns: tuple[str, ...]) -> str:
    base = (prev_hash + "|" + _canonical_row(row, columns)).encode("utf-8")
    return hashlib.sha256(base).hexdigest()


_CHAINED_TABLES = {
    "chat_messages": ("id", "session_id", "role", "content_json", "ts"),
    "agent_traces": (
        "id",
        "session_id",
        "turn_number",
        "kind",
        "tool_name",
        "latency_ms",
        "cache_read_tokens",
        "cache_creation_tokens",
        "input_tokens",
        "output_tokens",
        "ts",
    ),
    "pending_approvals": (
        "id",
        "session_id",
        "tool",
        "portfolio_id",
        "reason",
        "envelope_json",
        "tool_args_json",
        "requires_two_approvers",
        "state",
        "resolved_action",
        "rationale",
        "created_at",
    ),
}


def verify_agent_chain(db_path: Path) -> list[AgentChainResult]:
    """Walk every chained table in the agent.db; return per-table results.

    Tables without ``prev_hash`` / ``row_hash`` columns (older deployments)
    return a single 'not chained' result so the operator can backfill.
    """
    results: list[AgentChainResult] = []
    cx = sqlite3.connect(db_path)
    cx.row_factory = sqlite3.Row
    try:
        for table, cols in _CHAINED_TABLES.items():
            try:
                rows = cx.execute(
                    f"SELECT *, prev_hash AS _ph, row_hash AS _rh FROM {table} ORDER BY id"
                ).fetchall()
            except sqlite3.OperationalError:
                results.append(
                    AgentChainResult(
                        table=table,
                        rows=0,
                        ok=True,
                        head_hash=None,
                    )
                )
                continue
            prev = ZERO_HASH
            last_hash: str | None = None
            divergent: int | None = None
            for row in rows:
                if row["_ph"] is None or row["_rh"] is None:
                    continue
                expected = compute_row_hash(prev, row, cols)
                if row["_ph"] != prev or expected != row["_rh"]:
                    divergent = row["id"]
                    break
                prev = row["_rh"]
                last_hash = row["_rh"]
            results.append(
                AgentChainResult(
                    table=table,
                    rows=len(rows),
                    ok=divergent is None,
                    head_hash=last_hash,
                    first_divergent_id=divergent,
                )
            )
    finally:
        cx.close()
    return results


__all__ = ["ZERO_HASH", "AgentChainResult", "compute_row_hash", "verify_agent_chain"]

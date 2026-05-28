---
description: Batch ingestion via CSV — trades, curves, instrument master.
---

# CSV and batch

For batch loads:

- **Trades.** `upload_trades_csv` (T2; HITL above aggregate materiality). Send rows as JSON to the MCP tool — the agent can construct the call from a description, or you POST directly via `/mcp/call`.
- **Curves.** Drop a CSV in `data/curves/<ccy>-<date>.csv` (configurable path). The `ingest_curve` tool with `source="csv"` picks it up.
- **Instruments.** Bulk insert via `bondfoundry-engine` REST `/api/v1/instruments` or seed script for initial setup.

Aggregate notional matters: the gate's materiality check uses the sum, not the per-row max, so a 1000-row batch over $10M total routes to HITL even if each row is small.

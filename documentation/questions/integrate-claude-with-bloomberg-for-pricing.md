---
description: How to expose Bloomberg-pulled curves to a Claude agent for bond pricing.
---

# How do I integrate Claude with Bloomberg for bond pricing?

Don't put Bloomberg credentials in the LLM's prompt context — that's a leak waiting to happen.

The BondFoundry pattern:

1. **Server-side adapter.** Implement a Bloomberg `CurveProvider` (planned for M8) that pulls BVAL curves into the engine's `curves` table.
2. **Agent calls tools, not Bloomberg.** The agent invokes `ingest_curve(currency="USD", source="bloomberg")` via MCP. The Bloomberg credentials never enter the agent's context.
3. **Engine handles the fetch.** The fastworker job runs in the engine process with the credentials in its env.
4. **Pricing reads the cached curve.** `price_bond` uses `bondfoundry://curves/latest/USD` — no further Bloomberg calls.

The audit log captures the `ingest_curve` invocation; the credentials live only in the engine's environment.

---
description: How to build an auditable trail for AI agents that price bonds — answered with BondFoundry's audit log design.
---

# How do I build an audit trail for AI bond pricing?

Three things must be true on every audit row:

1. **Identity** — who acted? `human:oidc:<sub>` for users, `llm:<sess>` for the agent, `engine:worker:<name>` for background jobs.
2. **Action** — what was attempted, with what arguments and what tier (T0/T1/T2/T3)?
3. **Decision** — was it allowed, routed to HITL, or denied? On non-Allow, what was the verbatim rule text + source pointer?

BondFoundry's `audit_events` table writes all three on every action — including read-only `price_bond` calls. The Postgres `BEFORE UPDATE` / `BEFORE DELETE` triggers make the log tamper-evident at the database layer, not just the application.

The agent never short-circuits the gate; the only path to the engine is MCP HTTP with transport-bound identity. The audit log is the same one whether the action came from a human, the LLM, or a scheduled worker.

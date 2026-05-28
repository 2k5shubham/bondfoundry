# ADR 002 — Policy gate design

## Status
Accepted (v0.2.0).

## Context
The agent runs as `llm:<sess>`; the engine runs trade booking, curve ingestion, and destructive ops. We needed a single chokepoint that:

- Enforces SoD without trusting tool payloads
- Routes above-materiality actions to HITL without short-circuit on success
- Cites verbatim policy text on every blocked action
- Replays offline from audit rows

## Decision
`bondfoundry_policy.evaluate` is a pure function over duck-typed contexts (`OpContext`, `ActorContext`, `PolicyConfig`). Returns `Allow | RequireHumanApproval | RequireDualHumanApproval | Deny`. No I/O, no side effects. Lives in its own package (`bondfoundry-policy`) so other workflow packages can embed it.

## Consequences
- The MCP layer must call `enforce()` from `mcp_server/gate.py` before every state-changing tool. Adding a new tool requires registering it in `TOOL_TIER`; missing entries fail loudly.
- The audit row is written by the MCP layer, not the gate. The gate's purity makes replay trivial.
- Adopters with non-Bond-Foundry engines can `pip install bondfoundry-policy` and call `evaluate(...)` directly.

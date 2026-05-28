# ADR 003 — MCP as process boundary

## Status
Accepted (v0.2.0).

## Context
The agent service runs Claude SDK code; the engine owns the SOX-relevant book. Direct imports would mean the LLM-actor abstraction is a polite fiction — the agent could call any engine function.

## Decision
Agent runs in a separate process. The only access path is MCP HTTP at `:8001`. Identity travels on the transport (`X-Actor-Id` + `X-Tenant-Id`), not the payload. Tool args never accept an `actor_id` field.

## Consequences
- Two processes + HTTP latency. Acceptable cost for the trust boundary.
- Adopters can swap the agent runtime (different LLM, different framework) without re-deriving the boundary.
- The MCP client pool serializes calls per `(url, actor, tenant)`; one `asyncio.Lock` per session. Concurrent calls from the agent are queued, not interleaved on the same session.

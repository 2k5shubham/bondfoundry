# bondfoundry-agent

The BondFoundry agent service — a Claude-backed Bond Quant Analyst that drives the engine via MCP.

The agent has **no Python imports** from `bondfoundry-engine`. All access is via MCP HTTP. Identity is bound to the transport (`X-Actor-Id` header) so the LLM cannot impersonate a human; tenant + portfolio scope is bound the same way (`X-Tenant-Id`).

Endpoints (FastAPI on `:9000`):

- `POST /sessions` — create chat session; allocates `llm:<sess>` actor scoped to the authenticated human
- `POST /chat` and `POST /chat/stream` (SSE) — drive a Claude Agent SDK loop
- `POST /approvals/{id}/resolve` — humans approve/reject pending HITL envelopes
- `GET /auth/*`, `/tenants`, `/portfolios`, `/policy`, `/audit`, `/mcp/*`, `/eval/*` — auth + read proxies + introspection

Per-session orchestration state (chat history, traces, pending approvals) lives in a separate SQLite `agent.db` so the engine's book of record stays clean.

See [`/documentation/for-quants/`](../../documentation/for-quants/) for the agent design.

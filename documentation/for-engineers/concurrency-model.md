---
description: BondFoundry's concurrency model — async edges, sync gate, MCP session pooling.
---

# Concurrency model

- **Engine REST + MCP.** Async FastAPI + async SQLAlchemy. One Uvicorn process per ASGI app; horizontal scaling via replicas.
- **Policy gate.** Synchronous pure function. Called from async tool handlers (no I/O inside the gate, so no event-loop concern).
- **Agent service.** Async FastAPI; `claude-agent-sdk.query` is an async generator over the chat stream.
- **MCP client pool.** One pooled session per `(url, actor_id, tenant_id)` with an `asyncio.Lock` serialising calls. On error the session invalidates and the next call recreates it.
- **Fastworker.** Brokerless NNG-based control plane + subworker model. Tasks run synchronously at the worker boundary; async-inside-sync via a helper that spins a fresh event loop.
- **Audit writes.** Synchronous within the request transaction. The audit row commits with the action so a failed write rolls both back.

There is no thread pool or shared mutable state at the engine level. The only inter-process state is Postgres + `agent.db`.

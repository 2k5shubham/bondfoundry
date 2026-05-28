---
description: BondFoundry services, ports, and identity flow at a glance.
---

# Architecture at a glance

```
browser ─HTTP/SSE─▶ agent service (:9000)
                         │   Claude Agent SDK loop
                         │   X-Actor-Id: llm:<sess>
                         │   X-Tenant-Id: <tenant>
                         ▼
                 engine MCP (:8001) ────┐
                         │              │  policy gate (pure fn)
                         ▼              │  bondfoundry_policy.evaluate
                 engine REST (:8000)    │
                         │              ▼
                         └──▶ Postgres ──▶ audit_events (append-only)
                         │
                         └──▶ fastworker control plane (:6000)
                                  └──▶ subworkers (EOD, curves, scenarios)
```

- **Five packages:** `policy`, `authlib`, `engine`, `agent`, `eval`.
- **Two transport headers:** `X-Actor-Id` identifies who is acting; `X-Tenant-Id` scopes what they can see.
- **One database:** Postgres, with a separate SQLite `agent.db` for per-session orchestration state (chat, traces, pending approvals).
- **One LLM dependency:** the agent service calls Anthropic's API. The engine, policy, audit log, and eval harness are model-agnostic.

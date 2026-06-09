# Architecture

BondFoundry is split across a browser surface, an agent service, an
engine, a control plane, a FIX acceptor, and a notifications
dispatcher. Identity is transport-bound and the agent never imports
the engine in-process — every privileged call goes through MCP.

```
   browser (web/)  ──HTTP/SSE──>  agent service (:9000)
                                    │  Claude Agent SDK loop
                                    │  X-Actor-Id: llm:<sess>
                                    │  X-Tenant-Id: <tenant>
                                    ▼
                            engine MCP (:8001)  ──┐
                                    │             │   policy gate (pure fn)
                                    ▼             │   bondfoundry_policy.evaluate
                            engine REST (:8000)   │
                                    │             ▼
                                    └──> Postgres ──> audit_events (hash-chained, append-only)
                                    │
                                    └──> fastworker control plane (:6000)
                                    │       └──> subworkers (EOD, curves, scenarios)
                                    │
                                    └──> FIX 4.4 acceptor (:9876)
                                    │       └──> OMS New Order Single → create_trade (T2 + HITL)
                                    │
                                    └──> notifications dispatcher
                                            └──> Slack + Teams webhooks
```

## Identity propagation

Identity travels on `X-Actor-Id` (transport-bound — the LLM cannot
forge it) and `X-Tenant-Id` (also transport-bound and validated
against the actor's tenant). The agent has zero Python imports from
the engine; everything goes through MCP HTTP.

## Process map

| Process | Port | Role |
|---|---|---|
| Web UI | 5173 (dev) | Browser surface (chat, HITL queue, audit) |
| Agent service | 9000 | Claude Agent SDK loop driving the engine over MCP |
| Engine MCP | 8001 | MCP tool surface for the agent |
| Engine REST | 8000 | REST API for the web UI |
| Fastworker | 6000 | Control plane for EOD, curves, scenarios |
| FIX 4.4 acceptor | 9876 | OMS connectivity |
| Postgres | — | Append-only `audit_events`, instruments, trades |

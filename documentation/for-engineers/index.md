---
description: BondFoundry for engineers — architecture, MCP design, audit log internals, fastworker operations.
---

# For engineers

- **[Architecture at a glance](architecture-at-a-glance.md)** — services, ports, identity flow.
- **[Concurrency model](concurrency-model.md)** — async at the edges, sync in the policy gate.
- **[MCP internals](mcp-internals.md)** — how tools + resources + identity middleware fit together.
- **[Audit log design](audit-log-design.md)** — append-only, JSONB payloads, replay semantics.
- **[Fastworker operations](fastworker-operations.md)** — control plane, subworkers, cron schedules, scaling.
- **[Adding a curve provider](adding-a-curve-provider.md)** — extension points for new market data.
- **[Adding a trade feed](adding-a-trade-feed.md)** — wiring an OMS to `create_trade`.
- **[Database conventions](database-conventions.md)** — Decimal precision, tenant filters, FK rules.

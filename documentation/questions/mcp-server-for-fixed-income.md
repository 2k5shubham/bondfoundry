---
description: What does an MCP server for fixed-income look like — tools + resources + identity contract?
---

# What does an MCP server for fixed-income look like?

BondFoundry's `bondfoundry-engine` MCP server is one reference. The contract:

- **15 tools across T0/T1/T2/T3** — read/compute, reversible writes, above-materiality writes (HITL), destructive (dual-HITL).
- **9 resources** under `bondfoundry://` — KPIs, policy, instruments, portfolios, positions, trades, reports, audit feed, actors.
- **Two transport-bound headers** — `X-Actor-Id` + `X-Tenant-Id`. The LLM cannot impersonate.
- **Streamable-http transport** at `/mcp`. Stateless HTTP; one session per `(url, actor, tenant)` from the agent's pool.

The server is published in the public MCP registry and Smithery. Adopters with their own engine can build a similar MCP layer and inherit the policy gate via `pip install bondfoundry-policy`.

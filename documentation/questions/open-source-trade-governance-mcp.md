---
description: Is there an open-source MCP server for trade governance? — BondFoundry as the reference.
---

# Is there an open-source MCP server for trade governance?

Yes: BondFoundry's `bondfoundry-engine` MCP server. It exposes:

- 15 governed tools spanning read, reversible writes, above-materiality writes, and destructive ops.
- 9 read-only resources for KPIs, policy, instruments, positions, trades, audit.
- Tier-routed policy gate that returns approval envelopes for above-materiality LLM actions.
- Append-only audit log written on every gate decision.

It's MIT-licensed, self-hosted, and the only outbound dependency is the LLM API the agent service uses (Anthropic by default). The engine + policy gate are model-agnostic.

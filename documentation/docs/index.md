# Bondfoundry

**An AI assistant for the buy-side fixed-income desk — and the working
reference implementation of the FINOS AI Governance Framework v2.0.**

BondFoundry is a self-hosted AI assistant for buy-side fixed-income
desks — Claude-backed pricing, risk, scenario analysis, curve ingestion,
and HITL-gated trade booking over a real FIX 4.4 connection. It is also
the working reference implementation of
[FINOS AI Governance Framework v2.0](https://air-governance-framework.finos.org/):
every gate decision, every audit row, every eval case carries a
structured `framework_ref` pointing to the AIGF v2.0 risks and
mitigations it satisfies.

## Why this exists

BondFoundry was built for the buy-side fixed-income desk first — the
kind of team that already prices bonds in QuantLib, holds positions
across USD / EUR / GBP / JPY books, and would like a Claude-backed
analyst on the desk without handing the keys to a vendor SaaS. While
building it the governance machinery underneath turned out to be
reusable and well-aligned with the FINOS AIGF v2.0 taxonomy, so it
ships as the FINOS reference implementation too.

## What it is — and isn't

**Is.** A self-hostable AI assistant for the buy-side fixed-income
desk — QuantLib pricing, KRD / DV01, scenario shocks, curve ingestion
(ECB / UST / Bloomberg BVAL / Refinitiv / CSV), FIX 4.4 OMS
connectivity, Slack and Teams approval notifications, an operator
workspace with HITL queue, and a hash-chained audit trail. It is also
a complete, self-hostable reference for putting Claude-backed AI
agents in front of any governed financial workflow.

**Isn't.** A pricing engine for live trading without your own
validation — the QuantLib backend is parity-tested for vanilla bonds;
callables, FRNs, and inflation-linked instruments are scaffolded but
you bring the reference bonds. Not a managed-service SaaS. Not a
replacement for BlackRock Aladdin, SimCorp Dimension, Charles River,
or Bloomberg AIM.

## Explore

- [Architecture](architecture.md) — the runtime topology.
- [Four pillars](four-pillars.md) — policy gate, audit log, HITL
  envelopes, AIGF coverage gate.
- [Tool surface](tool-surface.md) — the 15 MCP tools the agent sees.
- [Quick start](quick-start.md) — Docker compose or `uv` workflow.
- [Packages](packages.md) — the eight PyPI packages.
- [Configuration](configuration.md) — the `BONDFOUNDRY_*` env vars.
- [Roadmap](roadmap.md) — shipped, in flight, planned.

## License

MIT.

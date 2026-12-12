---
description: BondFoundry glossary — terms used across the docs and the codebase.
---

# Glossary

**Actor.** A row in the `actors` table. Three kinds (`human`, `llm`, `engine`) carry semantically distinct trust. The SoD model relies on the kind prefix on every id.

**Approval envelope.** The structured `{requires_human_approval: true, policy_violation: {...}}` shape a tool returns when the gate routes the action to HITL. Persisted to `pending_approvals` in `agent.db`; surfaced in the workspace UI.

**Audit event.** A row in the `audit_events` table. Append-only. Carries verbatim rule text + JSON-pointer source for every blocked or routed action.

**Bond Quant Analyst.** The agent persona defined in `skills/bond_quant_analyst.md`. Loaded at startup with `{INJECTED_AT_LOAD: policy.X}` placeholders substituted from the live `PolicyConfig`.

**DV01.** Dollar value of one basis point. A risk measure equal to the price change of a bond when yields move 1bp. BondFoundry's risk engine reports DV01 per 100-face by default; the workspace UI multiplies by position size to surface dollar exposure.

**Fastworker.** The brokerless task queue BondFoundry uses for background work (curve ingestion, EOD valuation, scenario sweeps). No Redis broker; subworkers register with a control plane over NNG.

**Header-trust.** An auth backend that trusts an upstream reverse proxy to inject `X-Actor-Id`. The default for `BONDFOUNDRY_AUTH_BACKEND`. Critically insecure when exposed to the open internet — see [SECURITY.md](https://github.com/esploro-group/bondfoundry/blob/main/SECURITY.md).

**HITL.** Human-in-the-loop. A workflow where the LLM proposes but a human (different actor identity) confirms.

**Materiality threshold.** The notional above which an action requires HITL. Set globally in `policy.yaml#/materiality_usd`; overridable per portfolio.

**MCP.** Model Context Protocol. The transport BondFoundry uses to expose engine tools and resources to the agent. The agent has zero Python imports from the engine — everything goes through MCP HTTP.

**Policy gate.** The pure function `bondfoundry_policy.gate.evaluate`. Single chokepoint for every governed action. Returns `Allow | RequireHumanApproval | RequireDualHumanApproval | Deny`.

**Portfolio.** A tenant-scoped namespace for trades, positions, and reports. Access is granted explicitly per actor via `actor_portfolio_access`.

**SoD.** Segregation of duties. The principle that the actor proposing an action must differ from the actor confirming it. Enforced server-side by the gate.

**Tenant.** Top of the multi-tenant tree. Every actor, portfolio, and audit event belongs to exactly one tenant. Cross-tenant access is denied at the repository layer.

**Tier.** T0 / T1 / T2 / T3 — read-only / reversible / above-materiality / destructive. Routes actions through the gate by reversibility class.

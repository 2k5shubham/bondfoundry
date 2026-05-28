---
description: BondFoundry one-pager for a CISO / compliance officer.
---

# BondFoundry — one-pager

**What.** Open governance fabric for AI agents on the buy-side fixed-income desk. Self-hosted; MIT licensed.

**Controls.**

- Single chokepoint (policy gate) every state-changing action passes through.
- Tier routing by reversibility (T0/T1/T2/T3). HITL above materiality; dual-HITL on irreversible ops.
- Append-only audit log with Postgres triggers; verbatim policy text on every row.
- OIDC + signed-cookie sessions + multi-tenant + per-portfolio ACL.
- Continuous monitoring via the four-dimension eval harness (policy pass rate must be 100% in CI).

**Trust boundary.** Identity is bound to transport (`X-Actor-Id` header). LLM cannot impersonate. Agent has no Python imports from the engine.

**What it isn't.** Not a SaaS. Not a regulatory reporting tool. Not a replacement for your OMS.

**Pilot path.** 30/60/90: shadow → T1 writes → controlled HITL. See [adoption guide](../adoption/30-60-90-pilot-plan.md).

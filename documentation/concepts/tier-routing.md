---
description: Tier routing — how every tool is classified by reversibility.
---

# Tier routing

Every tool registered in `bondfoundry_policy.tiers.TOOL_TIER` carries a tier. The gate routes by tier first, then by actor + materiality.

| Tier | Reversibility | Gate behaviour |
|---|---|---|
| T0 | None — read-only | Always allows |
| T1 | Reversible | Allows for trader/manager + LLM; audited; denies viewer |
| T2 | Reversible, above-materiality matters | Auto-confirm below threshold; HITL above; denies LLM-blocked tools |
| T3 | Irreversible / destructive | Manager-only, dual-HITL, rationale required; LLM and engine actors denied outright |

Adding a new tool requires adding it to `TOOL_TIER` — missing entries fail loudly on first invocation. This is intentional; "default to T0" would be a silent governance bypass.

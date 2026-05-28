---
description: Pitch deck talking points for a CIO / head of trading audience.
---

# CIO pitch deck — talking points

**Slide 1 — the contradiction.** "Buy-side firms are under pressure to put AI agents in front of pricing, risk, and trade booking. The governance layer is what makes that safe — and every vendor keeps theirs proprietary."

**Slide 2 — the unlock.** "BondFoundry opens the governance layer: policy gate, audit log, HITL approvals, eval harness. Build your own agent on top, self-hosted, MIT-licensed."

**Slide 3 — what's in the box.** Engine, agent, policy package, auth library, eval harness, workspace UI. Docker compose demo runs in 60 seconds.

**Slide 4 — controls map.** SoD, materiality routing, append-only audit, dual-HITL on destructive ops, four-dimension eval as continuous monitoring.

**Slide 5 — pilot plan.** 30/60/90: shadow → T1 → controlled HITL. Compliance signs off after each phase.

**Slide 6 — cost.** Self-hosted infra (Postgres + a few containers). Anthropic API consumption (variable). One eng quarter to pilot.

**Slide 7 — what we ship next.** Bloomberg + Refinitiv adapters, FIX OMS gateway, signed releases.

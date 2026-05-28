---
description: 30-, 90-, and 5-minute scripts for demoing BondFoundry to different audiences.
---

# Demo script

## 30 seconds — the hook
"We took the policy gate every buy-side AI vendor keeps proprietary and open-sourced it. Same SoD, same materiality routing, same audit log."

## 90 seconds — three scenes
1. Ask the agent to price US10Y → it calls `price_bond`, returns dollar exposure framing.
2. Ask it to book a 50M trade → gate routes to HITL, modal appears with verbatim rule text.
3. Open the Advanced tab → audit feed shows the envelope + the human approval.

## 5 minutes — the deep dive
Add the tenant switcher, show how cross-tenant reads return 404. Open the eval report; show the policy dimension at 100% (any bypass would fail CI).

---
description: Practical migration notes for teams moving from BlackRock Aladdin.
---

# Moving from Aladdin

Aladdin centralizes the order book, risk engine, and reporting in one platform. BondFoundry deliberately splits these:

- **Order book + trade entry** stay in Aladdin (or your OMS). BondFoundry's `create_trade` tool is for the AI assistant's HITL flow, not a primary OMS replacement.
- **Pricing + risk + scenarios** move into BondFoundry's engine. Comparable outputs (DV01, key-rate durations, parallel shocks) are first-class.
- **The agent** is the new layer Aladdin doesn't have. It sits on top of the engine and routes through the policy gate.

Use Aladdin's CSV export to seed instruments + historical trades. Run BondFoundry in shadow mode for the first month and reconcile EOD reports.

---
description: What BondFoundry is for a buy-side audience — elevator pitch in fixed-income terms.
---

# What is BondFoundry?

BondFoundry is a self-hosted AI assistant for your fixed-income desk. Picture a Claude-backed quant analyst who:

- Prices any bond on demand, with DV01 translated to dollar daily P&L.
- Runs scenarios — "what if rates parallel-shock 100bp?" — across your portfolio in seconds.
- Ingests curves from ECB, US Treasury, your CSV cube, or Bloomberg/Refinitiv (planned).
- Proposes trade bookings, but never executes anything above your team's materiality threshold without your explicit approval.
- Logs every action — allowed, routed, or denied — in a tamper-evident audit table.

Unlike a vendor SaaS, you run the whole stack inside your network. The audit log lives in your Postgres. The policy file lives in your git. The Anthropic API is the only outbound call.

---
description: What BondFoundry is for a buy-side audience — elevator pitch in fixed-income terms.
---

# What is BondFoundry?

BondFoundry is a self-hosted AI assistant for your fixed-income desk. Picture a Claude-backed quant analyst who:

- Prices any bond on demand via QuantLib — ACT/ACT (ISDA / AFB / ICMA) day-counts, SIFMA / TARGET2 / JPX / Bank of England settlement calendars, Brent YTM solver that survives negative rates and non-USD books.
- Computes DV01, key-rate durations across the tenor grid, and translates them to dollar daily P&L.
- Runs scenarios — parallel shock, 2y-10y steepener, butterfly, Nelson-Siegel reshape — across your portfolio in seconds.
- Ingests curves from the ECB, US Treasury H.15, Bloomberg BVAL, Refinitiv (LSEG) RDP, or your internal CSV cube.
- Accepts orders from your OMS over FIX 4.4. Above-materiality `NewOrderSingle` messages get an `ExecutionReport(PendingNew)` and surface in the approval queue; the second `ExecutionReport` flows back when a manager approves or rejects.
- Pings Slack or Teams when an approval lands in your queue, with a deep link straight into the workspace approvals modal.
- Proposes trade bookings via chat, but never executes anything above your team's materiality threshold without your explicit approval — the LLM cannot forge an approval envelope (HMAC-signed, server-side verified).
- Logs every action — allowed, routed, or denied — in a hash-chained tamper-evident audit table. Every audit row carries a `framework_ref` you can grep by FINOS AIR-id, NIST 800-53 control, EU AI Act article, ISO 42001 clause, or SR 11-7 section.
- Survives an OpenTelemetry-shaped trace from chat input through MCP call through engine REST handler through fastworker job — one `trace_id` ties them all and joins back to the audit row's `correlation_id`.

Unlike a vendor SaaS, you run the whole stack inside your network. The audit log lives in your Postgres. The policy file lives in your git. The Anthropic API is the only outbound call (and your OIDC provider, and whatever market-data vendor you choose).

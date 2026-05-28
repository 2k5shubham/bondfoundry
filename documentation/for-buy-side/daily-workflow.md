---
description: A trader's typical day with BondFoundry — what to ask, what to approve, what to ignore.
---

# Daily workflow

## Morning open (8:30 local)

1. Open the workspace, select the portfolio you cover.
2. Ask "What's changed overnight?" — agent fetches `bondfoundry://status` + the audit feed since last login.
3. Pull the latest curve: "Ingest USD curve from US Treasury." — T1, auto-approves, queued in fastworker.

## Mid-day

- Pricing requests: "What's the DV01 on US10Y for 10M notional in dollars?" — T0, instant.
- Scenario stress: "Run +/- 100bp parallel ladder across my book." — T0 batch.

## Trade booking

- Below your portfolio's materiality threshold → auto-confirms, audit row.
- Above threshold → approval modal pops up. Capture your rationale; the audit log keeps it forever.

## EOD (16:30 local)

- Trigger `generate_eod_report` from the chat or wait for the scheduled run.
- Review the audit feed. Anything tagged `POLICY_VIOLATION` is a bypass attempt — investigate.

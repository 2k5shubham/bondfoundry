---
description: Month-end runbook — reconciliation, scenario sweeps, controller hand-off.
---

# Month-end

- **Day -3.** Lock the policy file. No `update_portfolio_policy` until the close completes.
- **Day -2.** Run scenario sweeps for each portfolio's stress book.
- **Day -1.** Reconcile `positions` against the OMS / fund admin's view.
- **Day 0 (close).** Snapshot the `audit_events` table; archive to long-term storage.
- **Day +1.** Run the eval harness's full battery as month-end evidence. Attach to the period's evidence pack.
- **Day +5.** Controller hand-off: deliver positions, P&L, audit extract, policy snapshot.

---
description: End-of-day workflow — what the agent + scheduled jobs do every business day.
---

# End-of-day workflow

1. **16:00 local — EOD trigger.** The agent (or a scheduled fastworker job) calls `generate_eod_report` per active portfolio.
2. **16:00–16:15 — Curve refresh.** `stale_curve_sweep` (cron `*/15`) checks for stale curves. Optionally auto-refreshes if `BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1`.
3. **16:15–16:30 — Valuation runs.** Subworkers execute `run_eod_task` per portfolio; results land in `reports` + `report_items`.
4. **16:30 — Workspace refresh.** The Vue KPI strip pulls the new totals from `bondfoundry://status`.
5. **16:45 — Operator sign-off.** Trader or ops reviews each portfolio's `total_market_value` against the OMS / fund admin.
6. **17:00 — Audit archive.** Weekly export of `audit_events` for the compliance archive (Fridays).

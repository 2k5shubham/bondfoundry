---
description: Intraday risk monitoring — DV01 sweep + threshold alerts.
---

# Intraday risk monitoring

- **Hourly DV01 sweep.** `calculate_portfolio_risk_task` runs against each active portfolio; results land in `agent_traces` for trend.
- **Threshold alerts.** Configure your monitoring (Datadog, Prometheus) to alert when DV01 changes > X bp/day or when `notional × dv01` exceeds a desk-level limit.
- **Scenario watches.** Run `run_scenario` against shock magnitudes you care about (typically ±25, ±50, ±100 bp). Surface the worst-case in the workspace KPI strip.

The audit log includes the trace rows so a post-mortem can replay the day's risk evolution.

---
description: Curve ingestion workflow — scheduled + ad-hoc.
---

# Curve ingestion

Two modes:

## Scheduled

`workers.schedules.stale_curve_sweep` runs every 15 minutes (cron). It flags curves older than `max_age_days=1` in the audit feed. Set `BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1` to auto-refresh; off by default so operators see the staleness before action.

## Ad-hoc

Ask the agent: *"Refresh the EUR curve from ECB."* — agent calls `ingest_curve(currency="EUR", source="ecb")`. Tool enqueues a fastworker job, returns the task id, audit row `TOOL_ALLOW`.

For CSV-based loads, drop the file in `data/curves/<ccy>-<date>.csv` and call `ingest_curve(source="csv")`.

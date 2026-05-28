---
description: End-of-day runbook — what runs, in what order, who covers escalations.
---

# EOD operations

1. **16:00 local** — `generate_eod_report` enqueued per active portfolio.
2. **16:15** — fastworker subworkers run the valuations; each writes a `reports` row.
3. **16:30** — workspace's KPI strip refreshes; ops verifies totals match the OMS.
4. **16:45** — if any portfolio's report is in `FAILED` status, escalate via the runbook. Common causes: missing curve, stale instrument data.
5. **17:00** — audit feed weekly export (Fridays) for compliance archive.

Escalations route to the on-call rotation. The `audit_events` rows for each EOD attempt provide the post-mortem context.

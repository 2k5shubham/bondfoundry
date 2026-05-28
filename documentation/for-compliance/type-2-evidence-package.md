---
description: What the SOC 2 Type 2 evidence package looks like — month by month.
---

# SOC 2 Type 2 evidence package

A Type 2 review covers a period (typically 6–12 months) and proves the controls operated effectively, not just by design. BondFoundry's monthly evidence per-control:

- **Access controls.** Monthly `actor_portfolio_access` snapshot + diff vs prior month.
- **Policy gate operation.** Monthly extract of `audit_events` grouped by `event_type`. `POLICY_VIOLATION` rate trend.
- **HITL flow.** Sample of 25 `APPROVAL_REQUESTED` → `APPROVAL_RESOLVED` pairs per month with rationale text.
- **Audit log integrity.** Monthly automated test: attempt `UPDATE audit_events`, capture trigger error. Embed in evidence pack.
- **Continuous monitoring.** Weekly eval reports. Policy dimension must hit 100%; CI fails otherwise.
- **Change management.** Git history of `policy.yaml` + Alembic migrations. Code review evidence per change.
- **Backup + restore.** Quarterly restore drill in a non-prod environment. Document RPO/RTO achieved.

v1.0 ships a CLI to bundle these automatically.

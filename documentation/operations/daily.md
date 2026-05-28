---
description: Daily operational checks for a BondFoundry deployment.
---

# Daily operations

- **Healthchecks.** `/healthz` on agent (:9000), engine REST (:8000), MCP (:8001), Postgres, fastworker control plane.
- **Audit feed sample.** Skim the last 24h for anomalies — unusual actors, repeated `POLICY_VIOLATION` rows, T3 attempts.
- **Pending approvals.** Queue depth — anything > 1h pending is operator-visible.
- **Curve freshness.** `bondfoundry://status` shows last curve dates per currency.
- **Worker queue.** Subworker lag (planned: control-plane metric); if non-zero for > 5 min, scale workers.

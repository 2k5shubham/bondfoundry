---
description: Restore a BondFoundry deployment from a Postgres backup.
---

# Restore from backup

1. **Stop** the engine, agent, and worker containers. Leave Postgres running.
2. **Restore.** `pg_restore -d bondfoundry <backup-file>`.
3. **Verify the triggers** survived: `\d audit_events` in psql should show `audit_no_update` + `audit_no_delete`.
4. **Re-test.** Try `UPDATE audit_events SET tool='x' WHERE id=1;` — should raise. If not, re-apply the migration.
5. **Start** services. `bondfoundry-engine` → `bondfoundry-mcp` → `bondfoundry-control-plane` → workers → `bondfoundry-agent`.
6. **Smoke.** `/healthz` on each service. Sign in. Ask the agent to read `bondfoundry://audit` — verify the restored rows are visible.

The `agent.db` SQLite is per-deployment; restore separately from its backup if needed (chat history is convenience, not SOX-critical).

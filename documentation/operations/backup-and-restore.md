---
description: Backup and restore procedures — Postgres, agent.db, policy file.
---

# Backup and restore

## Postgres
- `pg_dump` daily; retain 30 days hot + 7 years cold.
- Verify restore quarterly into a non-prod instance.
- Confirm `audit_events` triggers re-create after restore.

## agent.db (SQLite)
- Snapshot daily via SQLite's `.backup` command.
- Retain 30 days; older sessions can be archived since the SOX-relevant book lives in Postgres.

## policy.yaml + code
- Lives in git; the repository is the backup.
- Tag every production deploy so you can correlate `policy.yaml` snapshots with `audit_events` timestamps.

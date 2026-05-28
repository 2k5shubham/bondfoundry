# ADR 007 — Append-only audit in Postgres

## Status
Accepted (v0.2.0).

## Context
SOX (and SEC Rule 17a-4) require records to be tamper-evident. Application-layer guards can be bypassed by anyone with direct DB access.

## Decision
`audit_events` table carries `BEFORE UPDATE` + `BEFORE DELETE` triggers (`audit_no_modify()`) that RAISE. Once a row is written, only a schema-migration-level DROP TRIGGER could remove the guard — flagged in code review and recorded as a control change in the SOC 2 evidence pack.

## Consequences
- Audit rows are immutable post-commit. If a row is wrong, the corrective action is a compensating row, not an UPDATE.
- Migrations affecting the triggers are stability-critical (longer deprecation window post-v1.0).
- `pg_dump` + restore preserves the triggers; restore drills must verify the triggers re-create.

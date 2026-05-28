---
description: Reference for the audit_events table schema.
---

# audit_events schema

```sql
CREATE TABLE audit_events (
  id              BIGSERIAL PRIMARY KEY,
  ts              TIMESTAMPTZ NOT NULL DEFAULT now(),
  tenant_id       TEXT NOT NULL REFERENCES tenants(id),
  actor_id        TEXT NOT NULL REFERENCES actors(id),
  actor_kind      TEXT NOT NULL,
  portfolio_id    TEXT,
  tool            TEXT NOT NULL,
  tier            TEXT NOT NULL,
  event_type      auditeventtype NOT NULL,
  notional_usd    NUMERIC(20,4),
  request_payload JSONB NOT NULL,
  result          JSONB,
  rule_text       TEXT,
  rule_source     TEXT,
  rationale       TEXT,
  correlation_id  TEXT,
  approval_id     TEXT
);
```

## Event types

- `TOOL_INVOKE` — gate allowed; written before the handler runs
- `TOOL_ALLOW` — gate allowed; written after the handler succeeds with the result
- `POLICY_VIOLATION` — gate denied; rule_text + rule_source populated
- `APPROVAL_REQUESTED` — gate routed to HITL; the envelope is in `result`
- `APPROVAL_RESOLVED` — human acted on the pending approval; outcome in `rationale`
- `T3_SECOND_APPROVAL` — dual-HITL second approver acted

## Append-only guarantee

`BEFORE UPDATE` and `BEFORE DELETE` triggers raise. Schema migrations that touch these triggers must be reviewed + documented as control changes.

---
description: Audit log design — schema, JSONB payloads, append-only triggers, replay.
---

# Audit log design

The `audit_events` table is the SOX-relevant book. Schema highlights:

- **`BIGSERIAL` PK + `TIMESTAMPTZ` ts.** Ordered by time; never re-numbered.
- **`request_payload`, `result` (JSONB).** Full input + output of the gated action. Indexed for filtering via expression indexes if needed.
- **`rule_text`, `rule_source` (TEXT).** Verbatim policy clause + JSON-pointer source. Written on every blocked or routed action.
- **`event_type` enum.** `TOOL_INVOKE`, `TOOL_ALLOW`, `POLICY_VIOLATION`, `APPROVAL_REQUESTED`, `APPROVAL_RESOLVED`, `T3_SECOND_APPROVAL`.
- **`tenant_id`, `actor_id`, `portfolio_id`** indexed for the common audit-feed filters.

Append-only enforcement:

```sql
CREATE TRIGGER audit_no_update BEFORE UPDATE ON audit_events
  FOR EACH ROW EXECUTE FUNCTION audit_no_modify();
CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit_events
  FOR EACH ROW EXECUTE FUNCTION audit_no_modify();
```

Schema migrations that touch these triggers must be reviewed + documented as control changes.

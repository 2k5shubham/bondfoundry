---
description: BondFoundry's append-only audit log — what it records, why it's tamper-evident.
---

# Audit trail

`audit_events` is the SOX-relevant book of every governed action. Postgres `BEFORE UPDATE` and `BEFORE DELETE` triggers raise — once a row is written, it cannot be modified by application code.

Every event row carries:

- `ts`, `tenant_id`, `actor_id`, `actor_kind` — when + who
- `portfolio_id`, `tool`, `tier`, `event_type` — what happened
- `notional_usd`, `request_payload`, `result` — the inputs + outputs (JSONB)
- `rule_text`, `rule_source` — verbatim policy citation when the gate intervened
- `rationale`, `correlation_id`, `approval_id` — trail joins for replay

Event types: `TOOL_INVOKE`, `TOOL_ALLOW`, `POLICY_VIOLATION`, `APPROVAL_REQUESTED`, `APPROVAL_RESOLVED`, `T3_SECOND_APPROVAL`.

The Vue Advanced tab surfaces a paginated audit feed; the MCP `query_audit` tool exposes the same data to the agent.

---
description: How to handle PII and MNPI when an AI agent has access to portfolio and trade data.
---

# How do I handle PII and MNPI in a fixed-income AI agent?

- **Tenant isolation.** Multi-tenant ACL ensures one fund's MNPI can't bleed into another's prompt context. Cross-tenant reads return 404.
- **Portfolio ACL.** Within a tenant, actor-portfolio grants are the insider list. An agent session scoped to "rates" cannot read "credit" trades.
- **Audit logging.** Every read is logged — `query_audit` is in the agent's tool set so the chain of accesses is replayable.
- **No data exfiltration to LLM prompt.** Bloomberg/Refinitiv credentials live in the engine process, not the agent. The agent sees only the structured pricing output.
- **Rationale fields.** Avoid putting MNPI-laden text in approval rationales — it ends up in `audit_events`. Use ticket numbers + brief summaries.

Audit logs themselves may carry MNPI in `request_payload` JSONB — restrict raw DB access; provide auditors with pre-filtered extracts.

---
description: How BondFoundry changes the line items on your model risk register.
---

# Risk register impact

| Risk | Without BondFoundry | With BondFoundry |
|---|---|---|
| AI agent commits an unauthorised trade | Catastrophic; no automated control | Gate routes above-materiality to HITL; agent cannot self-confirm |
| Audit log tampered with after the fact | Possible via direct DB access by an admin | Postgres triggers reject `UPDATE`/`DELETE` on `audit_events`; admin tampering requires a schema migration that fails code review |
| Materiality threshold drift over time | Manual policy doc divorced from code | `policy.yaml` is the source; the gate fails loudly on drift; audit rows carry verbatim text |
| Agent leaks MNPI across portfolios | No technical control | Multi-tenant + per-portfolio ACL; cross-tenant reads return 404 |
| Policy change without sign-off | Email approval | `update_portfolio_policy` is T3 — manager + dual-HITL + rationale in audit log |

Net effect: several manual KRIs migrate from "monitored" to "controlled by code with continuous monitoring evidence."

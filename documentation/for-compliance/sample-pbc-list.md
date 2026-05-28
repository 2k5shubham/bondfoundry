---
description: Sample PBC (provided-by-client) list for an external audit.
---

# Sample PBC list

What an external auditor typically asks for, and where BondFoundry produces it:

| PBC item | Source |
|---|---|
| Policy document covering AI agent governance | `config/policy.yaml` + verbatim clauses in every audit row |
| List of all users with access to production | `actors` table where `kind = human` |
| Privilege grants per user per resource | `actor_portfolio_access` |
| Sample of high-risk transactions in the period | `audit_events` where `event_type IN ('APPROVAL_REQUESTED','APPROVAL_RESOLVED')` |
| Evidence of segregation of duties | `audit_events` for T3 ops — proposer + first approver + second approver are distinct |
| Independent challenge / model validation evidence | `evals/results/` JSON + HTML reports |
| Logical access reviews | quarterly extract of `actor_portfolio_access` with role changes |
| Change management evidence | git history of `policy.yaml` + Alembic migrations on `audit_events` schema |

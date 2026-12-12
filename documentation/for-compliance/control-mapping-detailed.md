---
description: Detailed control mapping — SOC 2 Common Criteria, SR 11-7, MAR, FCA SYSC.
---

# Control mapping (detailed)

See [`COMPLIANCE.md`](https://github.com/esploro-group/bondfoundry/blob/main/COMPLIANCE.md) at the repo root for the headline table. This page expands each control to a specific BondFoundry primitive:

## CC6.1 — Logical access
`bondfoundry_authlib` enforces OIDC token validation or header-trust with a documented proxy contract. Sessions are signed cookies (`itsdangerous`) with rotate-to-invalidate semantics.

## CC6.6 — Audit log integrity
Postgres `BEFORE UPDATE` and `BEFORE DELETE` triggers on `audit_events`. Application code cannot bypass. Schema migrations that affect the triggers go through code review + a noted control change.

## SR 11-7 — Independent validation
Above-materiality LLM proposals require human:manager confirmation. SoD enforced server-side: `Deny(SOD_SAME_ACTOR)` on proposer == confirmer. Dual-HITL on destructive ops.

## MAR Art. 7 — Insider information
`update_portfolio_policy` is T3 (manager + dual-HITL). A controller cannot quietly relax MNPI-handling thresholds without two-person sign-off recorded in the audit log.

## FCA SYSC 19F.2 — Senior managers
`human:oidc:<sub>` preserves the IdP's stable per-user identifier, matching the senior-manager attestation list.

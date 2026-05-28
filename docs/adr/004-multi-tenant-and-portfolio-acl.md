# ADR 004 — Multi-tenant + portfolio ACL

## Status
Accepted (v0.2.0).

## Context
A single deployment must serve multiple funds and many portfolios per fund, with strict isolation. Buy-side firms regularly run book separation for MNPI handling.

## Decision
- `tenants` is the top of the ACL tree.
- Every actor, portfolio, trade, position, report, and audit row carries a `tenant_id`.
- Within a tenant, `actor_portfolio_access` grants `viewer | trader | manager` per portfolio.
- Repositories filter every `SELECT` via `BaseRepository.scope_query(tenant_id=..., portfolio_ids=...)`.
- Cross-tenant reads return 404, not 401 (avoid leaking existence).
- LLM session actors inherit the human creator's grants verbatim — no privilege escalation.

## Consequences
- Instruments + curves are NOT tenant-scoped (reference data).
- Adding a tenant is a DB-level operation today; a tenant-creation tool is on the v1.0 roadmap.

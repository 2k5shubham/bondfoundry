---
description: Per-portfolio access control lists with role hierarchy (viewer < trader < manager).
---

# Portfolio ACLs

Access is granted explicitly — absence of a row in `actor_portfolio_access` is denial. Three roles, ordered by capability:

- **viewer** — T0 read tools only. Cannot run any T1+ action.
- **trader** — viewer + T1 (curve ingestion, EOD reports) + T2 (trade booking with HITL above materiality).
- **manager** — trader + T3 (destructive: `delete_instrument`, `purge_trades`, `update_portfolio_policy`). T3 still requires dual-HITL.

Roles live in `actor_portfolio_access.role`. An actor may have different roles on different portfolios — common for a head-of-desk who manages one book and views the rest.

LLM session actors inherit the human creator's full grant set: same portfolios, same roles. The LLM cannot escalate its own privileges since the access rows are immutable from the agent's perspective.

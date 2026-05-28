---
description: How BondFoundry supports multi-fund / multi-portfolio access control on a single deployment.
---

# How do I support multi-fund portfolio ACL?

Three tables do the work:

- `tenants` — one row per fund / legal entity. Top of the ACL tree.
- `portfolios` — one row per book within a fund. Carries `tenant_id` + `base_ccy`.
- `actor_portfolio_access` — explicit grant of `viewer` / `trader` / `manager` role per (actor, portfolio).

Cross-tenant reads return 404. Within a tenant, the agent's view is the intersection of its actor's grants. LLM session actors inherit the human's grants verbatim — no privilege escalation.

Per-portfolio policy overrides (materiality, LLM blocklist) live in `portfolio_policies`. The gate calls `config.effective_materiality(op.portfolio_id)` so a JPY portfolio gets its own threshold without polluting the USD parent's.

---
description: Multi-tenant isolation in BondFoundry — how tenants stay separate at the database level.
---

# Multi-tenant isolation

Every actor, portfolio, trade, position, report, and audit event is owned by a tenant. Cross-tenant reads return 404 (not 401 — we don't reveal whether another tenant's row exists).

- The auth deps (`bondfoundry/auth/deps.py`) load the actor row and resolve its tenant. A person's tenant comes from their `actors` row, a verified OIDC claim (`BONDFOUNDRY_OIDC_TENANT_CLAIM`) or, on single-tenant deployments, `BONDFOUNDRY_HUMAN_DEFAULT_TENANT`. Never from `X-Tenant-Id`: that header must match, or the request gets 403. Unknown people with no tenant source are refused, not created.
- `BaseRepository.scope_query` filters every `SELECT` by `tenant_id` (and `portfolio_id` when applicable).
- The MCP server's contextvar middleware refuses cross-tenant `X-Tenant-Id` headers (the actor's recorded tenant must match).
- Instruments and curves are shared across tenants (they're reference data, not tenant property). Trades / positions / reports are tenant-scoped.

LLM actors inherit tenant scope from the human who created the chat session. Once created, the LLM cannot escape its tenant — the agent service never sends a different `X-Tenant-Id` than the one stamped at session creation.

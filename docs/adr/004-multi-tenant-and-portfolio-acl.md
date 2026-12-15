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

## Amendment (December 2026): how a human actor gets a tenant

Issue [#61](https://github.com/esploro-group/bondfoundry/issues/61). Until this change the engine REST
dependency (`bondfoundry/auth/deps.py`) took the tenant from the `X-Tenant-Id` request header first
and auto-provisioned any unknown actor into it. A new `human:*` actor could therefore pick its own
tenant on its first request, and keep it.

Decision:

- A human actor's tenant comes, in this order, from its existing `actors` row, from a verified OIDC
  token claim named by `BONDFOUNDRY_OIDC_TENANT_CLAIM`, or from `BONDFOUNDRY_HUMAN_DEFAULT_TENANT`
  when an operator has set it. Only the last two provision a new row.
- An unknown human with none of these is refused with 403. No row is written.
- A tenant claim that disagrees with the actor's existing row is refused with 403. Moving a person
  between tenants is an administrator's change to the row, not something a token can do.
- `X-Tenant-Id` never chooses a human's tenant. If a request sends it, it must equal the resolved
  tenant, or the request gets 403.
- The claim is read only from a token whose signature, issuer, audience and expiry were checked. It
  travels on `request.state.tenant_id` and in the signed session cookie. The header-trust backend
  never sets it.
- `llm:*` and `engine:*` actors keep the earlier behaviour (header, then row, then
  `BONDFOUNDRY_DEMO_TENANT`; auto-provisioned on first contact), and an existing row still pins
  their tenant. Their tenant scoping on the MCP transport is tracked in
  [#1](https://github.com/esploro-group/bondfoundry/issues/1).
- `BONDFOUNDRY_HUMAN_DEFAULT_TENANT` is for single-tenant deployments. Leave it unset when one
  deployment serves several tenants.

Not decided here, and still open on #61: mapping IdP groups to tenants and portfolio roles, an admin
CLI to grant and revoke `actor_portfolio_access`, and SCIM provisioning. Portfolio roles are still
granted by writing to the database.

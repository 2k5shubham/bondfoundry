# Roadmap

BondFoundry is in alpha. The reference workflow is end-to-end functional;
the production-hardening work to v1.0 is in flight.

## Status legend

- ✅ shipped
- 🚧 in progress
- 📅 planned

## Milestones

### M0 — Repository foundation ✅
- uv workspace, five packages (`policy`, `authlib`, `engine`, `agent`, `eval`)
- Postgres + Alembic
- CI on every push (lint, typecheck, tests, docker build)

### M1 — Domain engine ✅
- Pricing (clean / dirty / YTM), risk (DV01, duration, convexity, KRD)
- Scenario shocks (parallel, twist, butterfly, custom term-structure)
- Cashflow generation across coupon frequencies + day-count conventions

### M2 — Multi-tenant + audit ✅
- `tenants`, `actors`, `portfolios`, `actor_portfolio_access`, `portfolio_policies`
- Append-only `audit_events` with Postgres triggers
- Repository tenant + portfolio filters

### M3 — Auth ✅
- OIDC (Entra ID, Okta, Auth0, Google Workspace) via `bondfoundry_authlib`
- Header-trust backend for reverse-proxy deployments
- Signed-cookie sessions (`itsdangerous`)

### M4 — MCP server ✅
- 15 tools across T0/T1/T2/T3
- 9 read-only resources (`bondfoundry://...`)
- Transport-bound identity (`X-Actor-Id` + `X-Tenant-Id`)

### M5 — Agent service ✅
- Claude Agent SDK loop + bond_quant_analyst skill
- SSE streaming chat, pending-approvals flow
- Dual-HITL replay for T3 tools

### M6 — Fastworker migration ✅
- Dramatiq removed; fastworker control plane + subworkers
- Cron schedules + OpenTelemetry tracing
- Engine workers attribute as `engine:worker:<name>` for audit clarity

### M7 — Workspace UI + eval ✅
- Vue 3 + Pinia workspace with Tenant + Portfolio scope picker
- Four-dimension eval harness (`bondfoundry-eval`)
- Append-only audit feed surfaced in the Advanced tab

### M8 — Curve provider expansion 🚧
- Bloomberg BVAL adapter
- Refinitiv adapter
- Internal CSV cube loader

### M9 — OMS integration 📅
- FIX 4.4 gateway behind a T2 trade-booking tool
- REST OMS adapter (generic)
- Settlement-date / counterparty validations

### v1.0 — SOC 2 Type 2 evidence pack 📅
- Continuous controls monitoring via the eval harness
- PBC list + walkthrough script for an external auditor
- Reference deployment topology with documented trust boundaries

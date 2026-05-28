# ADR 006 — Auth architecture

## Status
Accepted (v0.2.0).

## Context
The engine REST, the engine MCP, and the agent service all need the same auth contract. Earlier `X-API-Key` middleware was insufficient (no per-user identity, no OIDC support, no session model).

## Decision
- Extract auth to a standalone package `bondfoundry-authlib`.
- Three resolution layers in order: signed-cookie session → OIDC bearer → header-trust.
- Backend selected by `BONDFOUNDRY_AUTH_BACKEND = header-trust | oidc`.
- Engine REST + agent service both call `install_auth_middleware(app)` + `install_auth_routes(app)`.
- Engine MCP has its own transport-bound identity (X-Actor-Id header + ContextVar); auth happens at the proxy in front of MCP for prod deployments.

## Consequences
- Removed `X-API-Key`, `AUTH_ENABLED`, `API_KEYS` from `Settings`. No back-compat shim.
- Rotating `BONDFOUNDRY_SESSION_SECRET` invalidates every active session — the recovery / lockdown lever.

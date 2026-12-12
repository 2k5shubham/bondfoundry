---
description: How BondFoundry approaches security review and the trust boundaries operators inherit.
---

# Security review

The canonical document is [`SECURITY.md`](https://github.com/esploro-group/bondfoundry/blob/main/SECURITY.md). The headline:

- The `header-trust` auth backend assumes a trusted upstream reverse proxy. Exposing the agent or engine directly to the open internet with that backend is a critical misconfiguration — anyone can set `X-Actor-Id`.
- The `oidc` backend terminates IdP token validation at the agent. JWKS verification happens on every Bearer-token request.
- The audit log is append-only at the database level (Postgres triggers reject `UPDATE` and `DELETE`).
- The agent never imports the engine package directly. All access goes through MCP HTTP with transport-bound identity headers (`X-Actor-Id` + `X-Tenant-Id`).
- Report vulnerabilities to `security@bondfoundry.dev`.

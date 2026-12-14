---
description: How BondFoundry primitives fit into existing AI architectures.
---

# Integration patterns

## Drop-in policy gate

Install `bondfoundry-policy` (not on PyPI yet, see [#4](https://github.com/esploro-group/bondfoundry/issues/4); from a clone, `uv pip install ./packages/bondfoundry_policy`). Build your own `OpContext` + `ActorContext`; call `evaluate(...)`. Use the returned decision to gate your tool layer. No engine dependency.

## Drop-in auth library

Install `bondfoundry-authlib` (from a clone, `uv pip install ./packages/bondfoundry_authlib` until [#4](https://github.com/esploro-group/bondfoundry/issues/4) is fixed). `install_auth_middleware(app)` + `install_auth_routes(app)` gives any FastAPI app OIDC + header-trust + signed-cookie sessions with the same actor-id convention BondFoundry uses internally.

## MCP as the engine boundary

Wire your own agent runtime at the BondFoundry MCP server. Set `X-Actor-Id` + `X-Tenant-Id` from your auth layer. The gate, audit log, and HITL flow are inherited unchanged.

## Eval-harness reuse

Point `bondfoundry-eval` at any agent service that follows the chat-then-pending_approvals shape. Adapt the dimension scorers if your envelope schema differs.

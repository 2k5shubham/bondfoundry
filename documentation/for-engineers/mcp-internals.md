---
description: How BondFoundry's MCP server is wired — tools, resources, identity, gate, audit.
---

# MCP internals

The MCP server lives in `packages/bondfoundry_engine/src/bondfoundry/mcp_server/`. Five files:

- **`server.py`** — `build_app()` constructs a `FastMCP` instance and registers tools + resources + the actor-identity middleware.
- **`auth.py`** — Starlette middleware that pulls `X-Actor-Id` + `X-Tenant-Id` from headers into `ContextVar` instances. Dev fallback to `human:demo-user`/`demo` when `BONDFOUNDRY_ENV=dev`.
- **`gate.py`** — adapter that resolves the actor row, builds `OpContext` + `ActorContext`, calls `bondfoundry_policy.evaluate`, and writes the matching audit row. Returns the decision; raises `PolicyViolation` on Deny.
- **`tools.py`** — 15 `@mcp.tool(name="...")` functions. Each opens an async session, calls `enforce()`, executes, calls `record_tool_allow()`, commits.
- **`resources.py`** — 9 read-only `@mcp.resource("bondfoundry://...")` handlers. No audit rows; reads are cheap.

Transport: streamable-http at `/mcp` (default port 8001). Agents connect with `streamablehttp_client(url, headers={X-Actor-Id, X-Tenant-Id})`.

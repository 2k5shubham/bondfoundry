---
description: Notes on the BondFoundry MCP server's listing in the public MCP registry.
---

# MCP registry submission

The BondFoundry engine MCP server is published in the public MCP registry. Submission lives at `mcp/server.json`. The registry entry advertises:

- Server name: `bondfoundry-engine`
- Transport: streamable-http (HTTP/SSE) at `/mcp`
- Tools: 15 (T0 read + T1 reversible + T2 above-materiality + T3 destructive)
- Resources: 9 (`bondfoundry://...` URIs)
- Identity contract: `X-Actor-Id` + `X-Tenant-Id` headers — adopters MUST front this with auth

The smithery.yaml file ships the same metadata for the Smithery marketplace.

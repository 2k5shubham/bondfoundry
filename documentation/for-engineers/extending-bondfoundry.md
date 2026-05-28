---
description: Where to extend BondFoundry — adding tools, providers, OMS adapters, policy clauses.
---

# Extending BondFoundry

The clean extension points:

- **New MCP tool.** Add a function to `mcp_server/tools.py` with `@mcp.tool(name="...")`. Register its tier in `bondfoundry_policy.tiers.TOOL_TIER`. The gate enforces the rest.
- **New MCP resource.** Add a `@mcp.resource("bondfoundry://...")` handler in `mcp_server/resources.py`.
- **New curve provider.** Implement the `CurveProvider` protocol in `integrations/curve_providers.py`; register in the provider dict.
- **New OMS adapter.** Wire a new T2 tool that calls your OMS through the gate. Use `create_trade`'s shape as the template.
- **New policy clause.** Add a `PolicyReason` enum value in `bondfoundry_policy.clauses`. The gate path that triggers it returns the clause; the audit row carries the verbatim text.
- **New eval dimension.** Add a scorer module to `bondfoundry_eval.dimensions` + register it in `_SCORERS`.

Anything that touches the audit log schema or the policy gate's decision matrix is a major change — open an RFC.

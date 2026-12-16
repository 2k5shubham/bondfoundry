---
description: Check that bondfoundry-mcp is installed and the BondFoundry MCP tools answer
allowed-tools: Bash(bondfoundry-mcp --version), Bash(command -v bondfoundry-mcp)
---

Check the BondFoundry setup and report each step as ok or failed, with the fix for anything
that failed:

1. Run `bondfoundry-mcp --version`. If it fails, the fix is
   `uv tool install 'git+https://github.com/esploro-group/bondfoundry#subdirectory=packages/bondfoundry_engine'`,
   then restart the session. If it is installed but not on the agent's `PATH`, set
   `BONDFOUNDRY_MCP_BIN` to its full path. Stop here if it is missing.
2. Check that the `bondfoundry` MCP tools are available to you (`price_bond`, `bond_risk`,
   `bond_spreads`, `run_shift_ladder`, `check_policy`, `list_governed_tools`). If they are
   not, say so and suggest `/mcp` to see the server's status.
3. Call `price_bond` for a 4.25% semiannual ACT/ACT bond maturing 2033-11-15 at a flat
   yield of 4.40% on valuation date 2025-06-02. Report the clean price and YTM exactly as
   returned.
4. Call `check_policy` with `tool: create_trade`, `actor_kind: llm`, `role: trader` and
   `notional_usd: 25000000`. Report the decision and quote `clause.rule_text`, and say which
   policy file the server read (`policy_source`).

These are dry runs: the desk server records and sends nothing.

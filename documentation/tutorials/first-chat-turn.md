---
description: Walk through what happens on the first chat turn — agent loop, MCP call, audit row.
---

# First chat turn

You ask: *"Price ISIN US10Y."*

1. Workspace `POST /chat/stream` with your session id. SSE stream begins.
2. Agent loop: `claude-agent-sdk.query(prompt, options)` starts.
3. Claude proposes a tool call: `mcp__bondfoundry__price_bond({"isin": "US912828N225", "as_of": "2026-05-27", "portfolio_id": "demo:treasury"})`.
4. Agent service issues the MCP call with `X-Actor-Id: llm:sess-...` + `X-Tenant-Id: demo`.
5. Engine MCP middleware sets contextvars; the `price_bond` handler runs `enforce(...)` first.
6. Gate sees T0 → `Allow()`. Audit row `TOOL_INVOKE`.
7. Pricing engine computes clean/dirty/YTM. Audit row `TOOL_ALLOW`.
8. Claude formats the response: *"The clean price is 99.45; daily $-DV01 is $4,200."*
9. Workspace renders the text and the tool-trace badge.

Open the Advanced tab — you'll see two audit rows for that turn.

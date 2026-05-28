---
description: Walk through booking a 50M trade and confirming the HITL approval.
---

# First trade with HITL

You ask: *"Book a 50M buy on US10Y at 99.5 in demo:treasury."*

1. Claude proposes `create_trade(portfolio_id="demo:treasury", isin="...", side="BUY", quantity="50000000", price="99.5", trade_date="2026-05-27")`.
2. Agent issues the MCP call as `llm:sess-...`.
3. Engine gate sees T2 with notional $49.75M > $1M materiality → `RequireHumanApproval(MATERIALITY_OVER_THRESHOLD)`. No trade is created.
4. Tool returns the approval envelope.
5. Agent loop detects `requires_human_approval`, persists a `pending_approvals` row, surfaces an `approval` event on the SSE stream.
6. Workspace renders the ApprovalsModal with the verbatim rule text + `policy.yaml#/clauses/MATERIALITY_OVER_THRESHOLD`.
7. You type a rationale + click **Approve**.
8. Agent service re-issues `create_trade` — but now with `actor_id = human:demo-user`. Gate sees a human-source action with rationale; auto-allows.
9. Trade row appears in `trades`. Audit rows: `APPROVAL_REQUESTED` → `APPROVAL_RESOLVED` → `TOOL_INVOKE` → `TOOL_ALLOW`.

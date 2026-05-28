---
description: The structured response shape a tool returns when the policy gate routes to HITL.
---

# The approval envelope

When the policy gate decides an action needs human approval, the tool returns a structured envelope instead of executing:

```json
{
  "requires_human_approval": true,
  "requires_two_approvers": false,
  "policy_violation": {
    "reason": "MATERIALITY_OVER_THRESHOLD",
    "rule_text": "Action notional exceeds the materiality threshold for this portfolio…",
    "rule_source": "policy.yaml#/clauses/MATERIALITY_OVER_THRESHOLD"
  },
  "op": {"tool": "create_trade", "tier": "T2", "portfolio_id": "demo:treasury", "notional_usd": "5000000"}
}
```

The agent loop detects the `requires_human_approval` key, persists a `pending_approvals` row, and surfaces it in the workspace UI. The human's approval replays the original tool call with the human's actor id — the LLM never confirms its own action.

`requires_two_approvers: true` triggers the dual-HITL UX (T3 destructive ops). The first approval moves the state to `AWAIT_SECOND`; a second human (different actor id) must approve before the engine executes.

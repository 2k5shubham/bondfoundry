---
description: How to add a human-in-the-loop approval flow to AI-proposed trade booking.
---

# How do I add human-in-the-loop to trade booking?

Five primitives wired together:

1. **Tier the tool.** Trade-booking tool is T2 (above-materiality reversible). Register in `TOOL_TIER`.
2. **Compute notional at the tool boundary.** `quantity × price / 100` for bond trades.
3. **Call the gate.** `evaluate(op, actor, rationale, config)` returns `Allow | RequireHumanApproval | Deny`.
4. **Persist the envelope.** On `RequireHumanApproval`, return the structured `{requires_human_approval: true, policy_violation: {...}}` shape. Agent loop persists to `pending_approvals`.
5. **Replay on approval.** When the human approves with rationale, re-issue the tool call with the human's actor id. The gate sees a human-source action; auto-allows (rationale present, role sufficient).

This is exactly what BondFoundry's `create_trade` tool + agent loop + workspace ApprovalsModal implement. The pattern works for any T2 action.

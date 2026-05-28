---
description: Trade booking workflow — agent-proposed, HITL-confirmed, audited.
---

# Trade booking

Flow for the common case (above materiality):

1. **Agent proposes.** Trader asks for a trade; agent calls `create_trade` (T2).
2. **Gate routes to HITL.** Engine returns approval envelope. Agent persists `pending_approvals`.
3. **Workspace surfaces.** ApprovalsModal renders verbatim rule text + JSON-pointer source.
4. **Trader approves with rationale.** Agent re-issues with `human:*` actor id.
5. **Gate auto-allows.** Trade row in `trades` table; positions update.
6. **Audit chain.** `APPROVAL_REQUESTED → APPROVAL_RESOLVED → TOOL_INVOKE → TOOL_ALLOW` rows in `audit_events`.

Below-materiality trades auto-confirm but still get the rationale-required check if `notional > require_rationale_above_usd`.

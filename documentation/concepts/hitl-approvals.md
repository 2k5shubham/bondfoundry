---
description: Human-in-the-loop approvals — how T2 + T3 actions flow from agent proposal to engine execution.
---

# HITL approvals

## T2 (above-materiality) — single approver

1. LLM calls `create_trade` with 50M notional.
2. Engine gate returns `RequireHumanApproval(MATERIALITY_OVER_THRESHOLD)`. No trade is created.
3. Tool returns the approval envelope. Agent persists a `pending_approvals` row + surfaces it in the workspace.
4. Human clicks "Approve" with a rationale.
5. Agent re-issues `create_trade` with the human's actor id. Engine gate sees a human-source action; auto-allows (rationale present, role sufficient). Trade is created.
6. `audit_events` shows: `APPROVAL_REQUESTED` (envelope) → `APPROVAL_RESOLVED` → `TOOL_INVOKE` + `TOOL_ALLOW`.

## T3 (destructive) — dual approver

Same flow but `requires_two_approvers: true`:

1. First human approves → `pending_approvals.state = AWAIT_SECOND`.
2. Second human (must differ) approves → engine executes.

The agent service refuses a same-approver second attempt with 403.

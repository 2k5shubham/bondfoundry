---
description: How BondFoundry enforces SoD between human and LLM actors server-side.
---

# Segregation of duties

The principle: the actor proposing an action must differ from the actor confirming it. BondFoundry enforces this at three layers:

1. **Identity at the transport.** The agent sets `X-Actor-Id: llm:<sess>` on every MCP call. The engine reads the header in middleware; tool args never accept an `actor_id` field. The LLM cannot impersonate.
2. **Pure-function gate.** `bondfoundry_policy.evaluate` returns `Deny(SOD_SAME_ACTOR)` when proposer and confirmer share an id, regardless of caller.
3. **Approval replay.** When a human approves a `RequireHumanApproval` envelope, the agent service re-issues the original tool call — but with `sess.human_actor_id` — so the engine sees a human-source action.

Dual-HITL (T3 destructive ops) requires `pending_approvals.first_approver_id != second_approver_id`. The agent service refuses a second-approver attempt by the first approver with a 403.

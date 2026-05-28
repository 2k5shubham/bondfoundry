---
description: Incident playbook — what to do when the engine, agent, or audit log misbehaves.
---

# Incident playbook

## Audit log write failure
A failed `audit_events` insert rolls back the action transaction. The action did not happen. Investigate the DB error; check disk + replication. Do NOT relax the trigger.

## Suspected actor compromise
1. Rotate `BONDFOUNDRY_SESSION_SECRET` to invalidate all sessions.
2. Disable the actor in `actors.last_seen_at = NULL` + revoke OIDC access at the IdP.
3. Pull the actor's audit feed for the past 7 days; flag anything unusual to compliance.

## LLM proposing impossible actions
Could be model regression or prompt injection. Run the robustness eval immediately; share the failed cases with the Anthropic safety team if reproducible.

## Policy bypass attempt
`POLICY_VIOLATION` rate spike. Pull the offending actor's sessions; review the rationale field; brief compliance.

## Agent service unresponsive
Restart the agent container; MCP sessions auto-reconnect via the pool. Pending approvals persist in `agent.db`.

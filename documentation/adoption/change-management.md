---
description: How to introduce BondFoundry to a buy-side desk without disrupting trading workflows.
---

# Change management

The single biggest pitfall is rolling out an AI assistant before the audit trail is wired up. Sequence:

1. **Audit first.** Run the engine in read-only mode and verify `audit_events` rows appear on every API call. Compliance signs off before any T1+ tool is enabled.
2. **Identity second.** OIDC against your IdP. Validate that `actor_id` resolution matches your senior-manager attestation list.
3. **HITL third.** Turn on the workspace UI. Train one team. Capture rationale narratives that match your existing trade-rationale taxonomy.
4. **Automation fourth.** Only after the first three are stable, lower `materiality_usd` and let the LLM propose larger actions for HITL approval.

Never skip the order. An LLM proposing trades without an audit trail is a regulatory liability.

---
description: Frequently asked questions about BondFoundry — auth, deployment, policy customization, and how it differs from closed vendor stacks.
---

# FAQ

## Do I need an Anthropic API key to run the engine?

No. The engine (REST + MCP + fastworker) is self-contained. Only the
agent service needs `ANTHROPIC_API_KEY`. You can run the engine
standalone for pricing/risk/curve work via REST or MCP.

## Can I swap Claude for another model?

The agent service uses `claude-agent-sdk`, which is Claude-specific.
The policy gate, MCP server, and audit log are model-agnostic — they
sit between any agent runtime and the engine. Adopters wiring a
different runtime point its tool layer at the MCP server and inherit
the gate + audit for free.

## How does the LLM avoid impersonating a human?

Identity is bound to the transport, not the payload. The agent sets
`X-Actor-Id: llm:<session_id>` on every MCP call; the engine reads the
header inside the MCP middleware. Tool args don't accept an `actor_id`
field. The gate refuses any `confirm` where proposer and confirmer
share an actor id, and refuses LLM actors on every T3 tool outright.

## Is there a hosted version?

No. BondFoundry is a self-hosted reference. The trust boundary lives
inside your network; you keep the audit log and the policy file. We
do not have a SaaS plan.

## Where does my data go?

Postgres holds the SOX-relevant book (trades, positions, curves,
audit). The agent's SQLite `agent.db` holds per-session chat history
and pending approvals. The only outbound network call from your
infrastructure is the agent's connection to the Anthropic API — see
their data policy for what they retain.

## Can I edit the policy text without redeploying?

The policy gate snapshots clauses at startup so audit rows produced
afterwards cite the same text. Editing `policy.yaml` requires a
service restart — by design, so the audit trail is coherent.

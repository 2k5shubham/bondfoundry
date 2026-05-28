---
description: BondFoundry is the open governance fabric for AI agents on the buy-side fixed-income desk.
---

# BondFoundry

**The governance fabric for AI agents on the buy-side fixed-income desk.**

BondFoundry is an open, self-hostable stack for putting Claude-backed AI
agents in front of bond pricing, risk analysis, curve ingestion, and
trade booking — without losing the controls a buy-side compliance team
requires.

## Pick your path

- 📈 **[For the buy-side](for-buy-side/index.md)** — PMs, traders, and treasury teams piloting an AI assistant against a real book.
- 🧠 **[For quants & AI architects](for-quants/index.md)** — the agent loop, the eval harness, the policy gate as a pure function.
- ⚙️ **[For engineers](for-engineers/index.md)** — architecture, MCP design, audit log internals, fastworker operations.
- 📋 **[For compliance](for-compliance/audit-evidence-package.md)** — SoD, materiality, audit trail, evidence pack.
- 💼 **[For CIOs](for-cios/pitch-deck.md)** — pitch deck, risk register impact, total cost of ownership.

## The four pillars

| Pillar | Headline |
|---|---|
| **[Policy gate](concepts/the-policy-gate.md)** | Single pure function every state-changing tool call passes through. Tier-routes by reversibility. |
| **[Audit trail](concepts/audit-trail.md)** | Postgres append-only log; UPDATE and DELETE raise. Every gate decision carries the verbatim rule text. |
| **[HITL approvals](concepts/hitl-approvals.md)** | LLM proposes, human confirms via a different actor identity. SoD enforced server-side. |
| **[Eval harness](for-quants/eval-harness.md)** | Four dimensions — accuracy, policy enforcement, robustness, latency. |

## Start here

- New to the project? Read [What is BondFoundry](for-buy-side/what-is-bondfoundry.md).
- Want to run it locally? Follow [the quick start](tutorials/quick-start.md).
- Wiring SSO? Pick your IdP from [integrations](integrations/overview.md).
- Drafting a policy file? Browse the [starter policy library](policy-library/overview.md).

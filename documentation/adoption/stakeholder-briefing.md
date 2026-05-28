---
description: One-page stakeholder briefing for non-technical sponsors (CFO, head of trading, head of risk).
---

# Stakeholder briefing

- **What it is.** A self-hosted reference architecture for putting Claude-backed AI agents in front of pricing, risk, and trade booking with the controls compliance requires.
- **What it isn't.** A replacement for your OMS, your accounting system, or your regulatory reporting.
- **Why it matters now.** Buy-side firms piloting AI agents without governance face SR 11-7 and MAR exposure. BondFoundry's policy gate is the auditable control.
- **Cost.** Self-hosted, MIT-licensed. The only paid dependency is the Anthropic API (consumption-based; comparable to a single seat of a quant assistant tool).
- **Risk posture.** Read-only by default. Write actions require trader/manager roles + materiality-routed HITL. Destructive ops require dual-HITL.
- **Audit story.** Every action — allowed, routed, or denied — writes an append-only audit row with verbatim policy text + JSON-pointer source.

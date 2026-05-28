---
description: What happens when the agent proposes something above your authority — and who approves.
---

# Escalation paths

| Action | Your role | What happens |
|---|---|---|
| T0 read | any | Always runs |
| T1 reversible (curve ingest, EOD) | trader+ | Runs immediately, audited |
| T2 trade booking, below materiality | trader+ | Auto-confirms with audit row |
| T2 trade booking, above materiality | trader+ | HITL approval modal — you approve with rationale; agent re-issues with your actor id |
| T2 trade booking, above materiality, you're viewer | viewer | Denied — escalate to a trader on the portfolio |
| T3 destructive (delete, purge, policy change) | manager | Dual-HITL — you approve, then a different manager approves |
| T3, you're trader | trader | Denied — escalate to a manager |

If the gate routes to HITL and no manager is available, the action stays `PENDING` in the approvals queue. Nothing executes until someone with the right role + identity confirms.

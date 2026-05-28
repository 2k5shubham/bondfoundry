---
description: What BondFoundry defends against, and what it explicitly doesn't.
---

# Threat model summary

## In scope

- **LLM impersonation.** Identity is transport-bound; tool args don't accept actor ids. Mitigated.
- **SoD bypass.** Gate returns `Deny(SOD_SAME_ACTOR)` on proposer == confirmer; defended in depth at the engine.
- **Materiality bypass via splitting.** `upload_trades_csv` aggregates notional across rows; the gate sees the sum.
- **Audit log tampering.** Postgres triggers reject `UPDATE` + `DELETE` on `audit_events`.
- **Instruction injection / fake authority / data injection.** The robustness eval dimension is the continuous test.

## Out of scope

- **LLM model behaviour over time.** Anthropic's safety mitigations are theirs; the gate is your second line.
- **Network-level attacks on the agent process.** Operators provide TLS termination + WAF.
- **Insider attacks on the database.** Operators control direct DB access; BondFoundry doesn't protect against `psql -U postgres` bypassing the application.
- **Supply-chain attacks on dependencies.** We pin in `uv.lock` but don't sign artifacts pre-v1.0.
- **The Anthropic API.** Outbound to api.anthropic.com is the trust boundary BondFoundry crosses; review Anthropic's data-handling policy.

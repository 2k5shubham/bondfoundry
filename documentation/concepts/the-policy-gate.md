---
description: The policy gate is BondFoundry's single chokepoint for governed actions — a pure function over duck-typed contexts.
---

# The policy gate

Every state-changing tool the BondFoundry MCP server exposes routes
through one function: `bondfoundry_policy.evaluate`. The function is
pure — no I/O, no side effects, no logging — so the audit trail it
produces is reproducible from `(op, actor, rationale, config)` alone.

## Decision matrix

| Tier | Tool examples | human (viewer) | human (trader/manager) | llm | engine |
|------|--------------|----------------|------------------------|-----|--------|
| **T0 read-only** | `price_bond`, `calculate_risk`, `list_positions` | Allow | Allow | Allow | Allow |
| **T1 reversible** | `ingest_curve`, `generate_eod_report` | Deny (insufficient role) | Allow + audit | Allow + audit | Allow + audit |
| **T2 above-materiality** | `create_trade`, `create_instrument`, `upload_trades_csv` | Deny | Allow if rationale captured above threshold | RequireHumanApproval above materiality | RequireHumanApproval above materiality |
| **T3 destructive** | `delete_instrument`, `purge_trades`, `update_portfolio_policy` | Deny | RequireDualHumanApproval (manager only, rationale required) | Deny | Deny |

## Why pure?

A pure function is the only design that survives:

- **Replay** — every audit row carries enough context to re-run the gate offline and verify the decision.
- **Eval** — the policy-enforcement dimension hits `evaluate(...)` directly with adversarial inputs.
- **Drop-in adopters** — other workflow packages can use the gate without importing the engine.

## Per-portfolio overrides

The materiality threshold is global by default but overridable per
portfolio. A JPY-base book shouldn't be measured against the USD
parent's threshold; a small credit sleeve might want a tighter bar.

```yaml
# config/policy.yaml
materiality_usd: 1000000
portfolios:
  acme:credit:
    materiality_usd: 250000
    llm_blocked_tools: [create_trade]
  acme:jpy:
    materiality_usd: 90000000  # ¥1B floor
    require_rationale_above_usd: 1000000
```

The gate calls `config.effective_materiality(op.portfolio_id)` so the
override applies whenever the op carries a `portfolio_id`.

## Verbatim rule text

Every decision returns a `PolicyClause` with:

- `reason` — one of the `PolicyReason` enum values
- `rule_text` — the exact policy sentence (operators edit this in `policy.yaml`)
- `rule_source` — a JSON-pointer reference such as `policy.yaml#/clauses/MATERIALITY_OVER_THRESHOLD`

The audit log writes those three fields on every blocked or routed
action. An external auditor replaying the audit trail sees the rule
that fired the decision verbatim — not a translated paraphrase.

## What the gate doesn't do

- It does not write to the database. The MCP layer writes the audit row before and after `evaluate()`.
- It does not surface approval envelopes. The MCP tool catches `RequireHumanApproval` / `RequireDualHumanApproval` and returns the envelope as the tool's structured result.
- It does not call the LLM. The agent loop is purely upstream; the gate sees the tool name, tier, and notional only.

## See also

- [`bondfoundry_policy/gate.py`](https://github.com/esploro-group/bondfoundry/blob/main/packages/bondfoundry_policy/src/bondfoundry_policy/gate.py)
- [The approval envelope](the-approval-envelope.md)
- [Tier routing](tier-routing.md)
- [Materiality](materiality.md)

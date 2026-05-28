---
description: Pension fund — very high materiality; quarterly rebalance cadence.
---

# Pension Fund

Pension fund — very high materiality; quarterly rebalance cadence.

- **Materiality:** $25,000,000 (T2 routes to HITL above this)
- **Rationale threshold:** $2,500,000 (humans must record rationale above this)
- **LLM blocked tools:** none
- **Per-portfolio overrides:** 1

## YAML

Copy [`pension-fund.yaml`](pension-fund.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 25000000
require_rationale_above_usd: 2500000
llm_blocked_tools: []

portfolios:
  pension:credit:
    materiality_usd: 10000000
```

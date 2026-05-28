---
description: Multi-strategy fund with per-strategy portfolio overrides.
---

# Multi Strategy Fund

Multi-strategy fund with per-strategy portfolio overrides.

- **Materiality:** $2,000,000 (T2 routes to HITL above this)
- **Rationale threshold:** $250,000 (humans must record rationale above this)
- **LLM blocked tools:** none
- **Per-portfolio overrides:** 3

## YAML

Copy [`multi-strategy-fund.yaml`](multi-strategy-fund.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 2000000
require_rationale_above_usd: 250000
llm_blocked_tools: []

portfolios:
  fund:rates:
    materiality_usd: 5000000
  fund:credit:
    materiality_usd: 500000
  fund:fx:
    materiality_usd: 1000000
```

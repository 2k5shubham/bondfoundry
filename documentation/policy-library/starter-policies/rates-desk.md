---
description: Rates desk at a mid-size asset manager — long-only treasury book with moderate materiality.
---

# Rates Desk

Rates desk at a mid-size asset manager — long-only treasury book with moderate materiality.

- **Materiality:** $5,000,000 (T2 routes to HITL above this)
- **Rationale threshold:** $500,000 (humans must record rationale above this)
- **LLM blocked tools:** none
- **Per-portfolio overrides:** 1

## YAML

Copy [`rates-desk.yaml`](rates-desk.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 5000000
require_rationale_above_usd: 500000
llm_blocked_tools: []

portfolios:
  demo:treasury:
    materiality_usd: 25000000
```

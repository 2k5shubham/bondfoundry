---
description: Sovereign wealth fund — highest materiality with per-jurisdiction overrides.
---

# Sovereign Wealth

Sovereign wealth fund — highest materiality with per-jurisdiction overrides.

- **Materiality:** $50,000,000 (T2 routes to HITL above this)
- **Rationale threshold:** $5,000,000 (humans must record rationale above this)
- **LLM blocked tools:** none
- **Per-portfolio overrides:** 4

## YAML

Copy [`sovereign-wealth.yaml`](sovereign-wealth.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 50000000
require_rationale_above_usd: 5000000
llm_blocked_tools: []

portfolios:
  swf:usd:
    materiality_usd: 50000000
  swf:eur:
    materiality_usd: 45000000
  swf:jpy:
    materiality_usd: 35000000
  swf:gbp:
    materiality_usd: 50000000
```

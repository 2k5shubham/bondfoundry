---
description: Credit desk — tighter materiality and an LLM blocklist on destructive instrument ops.
---

# Credit Desk

Credit desk — tighter materiality and an LLM blocklist on destructive instrument ops.

- **Materiality:** $1,000,000 (T2 routes to HITL above this)
- **Rationale threshold:** $100,000 (humans must record rationale above this)
- **LLM blocked tools:** delete_instrument, purge_trades
- **Per-portfolio overrides:** 0

## YAML

Copy [`credit-desk.yaml`](credit-desk.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 1000000
require_rationale_above_usd: 100000
llm_blocked_tools: ['delete_instrument', 'purge_trades']
```

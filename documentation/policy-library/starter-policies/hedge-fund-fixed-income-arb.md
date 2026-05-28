---
description: Fixed-income arbitrage hedge fund — low materiality, high-touch desk.
---

# Hedge Fund Fixed Income Arb

Fixed-income arbitrage hedge fund — low materiality, high-touch desk.

- **Materiality:** $500,000 (T2 routes to HITL above this)
- **Rationale threshold:** $50,000 (humans must record rationale above this)
- **LLM blocked tools:** create_trade, upload_trades_csv
- **Per-portfolio overrides:** 0

## YAML

Copy [`hedge-fund-fixed-income-arb.yaml`](hedge-fund-fixed-income-arb.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 500000
require_rationale_above_usd: 50000
llm_blocked_tools: ['create_trade', 'upload_trades_csv']
```

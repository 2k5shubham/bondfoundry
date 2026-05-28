---
description: Pre-launch fund — lowest materiality during controls buildout.
---

# Pre Launch Fund

Pre-launch fund — lowest materiality during controls buildout.

- **Materiality:** $100,000 (T2 routes to HITL above this)
- **Rationale threshold:** $10,000 (humans must record rationale above this)
- **LLM blocked tools:** create_trade, create_instrument, upload_trades_csv, delete_instrument, purge_trades, update_portfolio_policy
- **Per-portfolio overrides:** 0

## YAML

Copy [`pre-launch-fund.yaml`](pre-launch-fund.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 100000
require_rationale_above_usd: 10000
llm_blocked_tools: ['create_trade', 'create_instrument', 'upload_trades_csv', 'delete_instrument', 'purge_trades', 'update_portfolio_policy']
```

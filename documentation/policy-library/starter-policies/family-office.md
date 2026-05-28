---
description: Family office — conservative; small team; broad LLM blocklist.
---

# Family Office

Family office — conservative; small team; broad LLM blocklist.

- **Materiality:** $250,000 (T2 routes to HITL above this)
- **Rationale threshold:** $25,000 (humans must record rationale above this)
- **LLM blocked tools:** create_trade, delete_instrument, purge_trades, update_portfolio_policy
- **Per-portfolio overrides:** 0

## YAML

Copy [`family-office.yaml`](family-office.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 250000
require_rationale_above_usd: 25000
llm_blocked_tools: ['create_trade', 'delete_instrument', 'purge_trades', 'update_portfolio_policy']
```

---
description: Institutional treasury asset manager — high materiality, large positions.
---

# Treasury Asset Manager

Institutional treasury asset manager — high materiality, large positions.

- **Materiality:** $10,000,000 (T2 routes to HITL above this)
- **Rationale threshold:** $1,000,000 (humans must record rationale above this)
- **LLM blocked tools:** none
- **Per-portfolio overrides:** 0

## YAML

Copy [`treasury-asset-manager.yaml`](treasury-asset-manager.yaml) verbatim into your `config/policy.yaml`,
or merge with your existing clause text overrides.

```yaml
materiality_usd: 10000000
require_rationale_above_usd: 1000000
llm_blocked_tools: []
```

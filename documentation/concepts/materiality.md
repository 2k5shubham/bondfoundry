---
description: Materiality thresholds — how the policy gate routes actions by notional.
---

# Materiality

The materiality threshold is the dollar notional above which an action requires human approval. Default `BONDFOUNDRY_MATERIALITY_USD=1000000`. Overridable per portfolio via `policy.yaml#/portfolios/<id>/materiality_usd`.

The gate checks `op.notional_usd > config.effective_materiality(op.portfolio_id)`. For `create_trade`, notional is computed as `quantity × price / 100`. For `upload_trades_csv`, it's the sum across all rows in the batch — preventing the agent from splitting a large trade into below-threshold pieces.

A separate `require_rationale_above_usd` threshold (default $250K) forces humans to capture a rationale even when the action is below the HITL bar. This populates the rationale field in `audit_events`.

Both thresholds are dollar-denominated; portfolios in other base currencies should override them with the equivalent base-currency value (e.g. `acme:jpy` → `materiality_usd: 90000000` to encode a ¥1B floor).

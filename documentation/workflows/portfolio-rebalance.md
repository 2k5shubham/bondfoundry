---
description: Portfolio rebalance workflow — multi-trade with aggregate-notional materiality.
---

# Portfolio rebalance

A rebalance is multiple trades — possibly tens of them — submitted together.

1. Construct the rows (programmatically or via the agent's `upload_trades_csv`).
2. The agent calls `upload_trades_csv(portfolio_id=..., rows=[...], rationale="Q2 rebalance per IC memo")`.
3. Tool sums `quantity × price / 100` across all rows.
4. Gate sees aggregate notional > materiality → routes to HITL.
5. Manager approves the batch atomically (or rejects).
6. On approval, all rows commit in one transaction.

The aggregate check prevents the LLM from splitting a $50M trade into 1000 below-threshold pieces.

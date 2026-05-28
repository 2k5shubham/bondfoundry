---
description: A 30/60/90-day plan for piloting BondFoundry against a real book.
---

# 30/60/90 pilot plan

## Days 0–30 — set up + shadow
- Deploy in a sandbox alongside the existing pricing/risk stack.
- Ingest one currency's curves; load a slice of instruments.
- Run the agent in read-only mode (T0 tools only) against historical questions; compare outputs to the incumbent.
- Seed `actor_portfolio_access` with viewer roles only.

## Days 30–60 — limited write
- Promote one trader to `trader` role on one portfolio.
- Enable T1 tools (`ingest_curve`, `generate_eod_report`); audit feed is the gate's smoke test.
- Run the policy + robustness eval dimensions weekly.

## Days 60–90 — controlled HITL
- Enable T2 (`create_trade`) on a small portfolio.
- Set `materiality_usd` low enough that real trades route to HITL.
- Use the approvals modal in production. Capture rationale narratives.
- Report to compliance with the audit log + eval report bundle.

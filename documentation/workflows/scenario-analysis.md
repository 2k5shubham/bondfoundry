---
description: Scenario analysis workflow — parallel / twist / butterfly / custom shocks.
---

# Scenario analysis

Ask the agent: *"Run a +/- 100bp parallel ladder across acme:treasury."* The agent calls `run_shift_ladder` (T0). For a single shock: `run_scenario` with `shift_type=parallel|twist|butterfly`. For a custom term-structure: pass `custom_shifts` as a dict (planned: extend the tool surface to accept it).

Per-portfolio:

```python
run_scenario_task(portfolio_id="acme:treasury",
                 as_of_date="2026-05-27",
                 shift_type="parallel", magnitude_bp=100)
```

Use the workspace's chat to surface portfolio-wide P&L; use the REST `/api/v1/pricing/scenario` for programmatic ingestion into your own reporting.

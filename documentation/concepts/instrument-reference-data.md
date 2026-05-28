---
description: How BondFoundry models bond instruments — ISIN, coupon, day-count, schedule.
---

# Instrument reference data

The `instruments` table stores bond definitions:

- ISIN (primary identifier)
- Issuer, currency, face value
- Coupon rate + frequency (`ANNUAL` / `SEMIANNUAL` / `QUARTERLY` / `MONTHLY`)
- Day-count convention (`ACT_ACT` / `ACT_360` / `ACT_365` / `THIRTY_E_360` / `THIRTY_360`)
- Issue date + maturity date
- Optional calendar (for business-day adjusted schedules)

Instruments are shared across tenants by design — bond reference data is not tenant property. Tenants have visibility into the full instrument universe but can only act on those linked to their portfolios via trades + positions.

The MCP `list_instruments` + `get_instrument` tools surface the schema to the agent. T2 `create_instrument` adds a new bond + routes to HITL above the rationale threshold; T3 `delete_instrument` requires dual-HITL.

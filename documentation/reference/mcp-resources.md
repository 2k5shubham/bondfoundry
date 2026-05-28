---
description: Reference for every MCP resource (bondfoundry:// URI).
---

# MCP resources

Read-only. No audit row written; safe to call frequently.

| URI | Returns |
|---|---|
| `bondfoundry://status` | KPI snapshot for the active tenant |
| `bondfoundry://policy` | Effective `PolicyConfig` (clauses, thresholds, overrides) |
| `bondfoundry://instruments` | Paginated reference data (max 200) |
| `bondfoundry://portfolios` | Portfolios accessible to the active actor + role |
| `bondfoundry://positions/{portfolio_id}` | Current positions |
| `bondfoundry://curves/latest/{currency}` | Most recent curve for currency |
| `bondfoundry://trades/{portfolio_id}` | Recent trades (max 100) |
| `bondfoundry://reports/{portfolio_id}/{as_of}` | One EOD/scenario report |
| `bondfoundry://audit` | Recent audit events (max 50) |
| `bondfoundry://actors` | Actors in the active tenant |

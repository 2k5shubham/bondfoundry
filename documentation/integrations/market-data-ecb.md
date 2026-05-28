---
description: Ingesting euro yield curves from the ECB Statistical Data Warehouse.
---

# Market data — ECB

Default for EUR-denominated bonds. No credentials required (public API).

```
ECB_API_BASE_URL=https://data.ecb.europa.eu/api/data
```

`ingest_curve(currency="EUR", source="ecb")` pulls the latest published curve and writes to `curves` + `curve_points`. Scheduled by `workers.schedules.stale_curve_sweep` every 15 minutes if `BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1`.

ECB curves are par yields; the engine treats them as such when pricing.

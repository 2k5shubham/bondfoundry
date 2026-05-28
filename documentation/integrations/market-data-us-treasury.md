---
description: Ingesting US Treasury par yield curves from fiscaldata.treasury.gov.
---

# Market data — US Treasury

Default for USD-denominated bonds. No credentials required (public API).

```
UST_API_BASE_URL=https://api.fiscaldata.treasury.gov/services/api/fiscal_service
```

`ingest_curve(currency="USD", source="ust")` fetches the most recent daily par yield curve. Cached after first fetch per day.

---
description: Adding a new curve provider — Bloomberg, Refinitiv, your internal CSV cube.
---

# Adding a curve provider

1. Implement the `CurveProvider` protocol (`integrations/curve_providers.py`). Three methods: `fetch_curve(currency, date)`, `available_currencies()`, `provider_name`.
2. Register the implementation in the providers dict so `MarketDataService(source="bloomberg")` resolves it.
3. Add credentials to `.env.example` + `documentation/reference/env-vars.md`.
4. Add an integration test in `packages/bondfoundry_engine/tests/test_curve_providers.py` that fetches a known-good curve.
5. If the provider needs background polling, schedule a job in `workers/schedules.py`.

The agent picks the provider via the `source` arg on `ingest_curve`. The gate doesn't care which provider — it only sees the tool name + tier.

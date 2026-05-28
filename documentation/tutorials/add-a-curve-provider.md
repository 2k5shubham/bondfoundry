---
description: Add a new curve provider to BondFoundry.
---

# Add a curve provider

1. **Implement the protocol** in `packages/bondfoundry_engine/src/bondfoundry/integrations/curve_providers.py`:

   ```python
   class MyProvider:
       provider_name = "myprovider"

       async def fetch_curve(self, currency: str, date: date) -> YieldCurve: ...
       def available_currencies(self) -> list[str]: ...
   ```

2. **Register** in the providers dict so `MarketDataService(source="myprovider")` resolves it.
3. **Add credentials** to `.env.example` and `reference/env-vars.md`.
4. **Write an integration test** in `packages/bondfoundry_engine/tests/test_curve_providers.py`.
5. **Run** `ingest_curve(source="myprovider", currency="USD")` via MCP and verify the row lands in `curves`.

The gate doesn't care which provider; it sees the tool name + tier.

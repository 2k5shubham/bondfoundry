---
description: Migrating a spreadsheet-driven pricing + risk workflow onto BondFoundry.
---

# Moving from spreadsheets

Spreadsheets work until they don't. The migration:

1. Catalog the spreadsheets — which cells compute prices, which compute DV01, which compute scenario P&L? BondFoundry replaces all three.
2. Load instrument metadata via the REST `/api/v1/instruments` endpoint or directly into Postgres via the seed script.
3. Replace formulas with `price_bond` / `calculate_risk` calls — either programmatically (REST) or by asking the agent in natural language.
4. Keep the spreadsheet as a reconciliation tool for the first month; compare BondFoundry's outputs side by side.
5. Once tolerances match, retire the spreadsheet to a read-only archive.

The audit log gives you the trail your spreadsheets never had.

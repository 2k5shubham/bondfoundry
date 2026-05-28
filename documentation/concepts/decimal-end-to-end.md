---
description: Why BondFoundry uses Decimal everywhere — never float — for money math.
---

# Decimal end-to-end

Floats are forbidden in any money path. Pricing engines accept and return `Decimal`; SQLAlchemy columns are `Numeric(20,4)` or `Numeric(15,2)` depending on resolution; the MCP tool layer serialises Decimals to JSON strings (`"5000000.0000"`) so the LLM never sees a `1.0000000000001` artifact.

Round only at boundaries:

- **Presentation** — the workspace UI formats `Decimal` via `Intl.NumberFormat` with explicit fraction-digits.
- **External handoff** — settlement systems get whatever precision they specify.

The materiality threshold is `Decimal`. The audit log's `notional_usd` is `Numeric(20,4)`. The eval harness reads them back as `Decimal` so the policy dimension catches any silent rounding drift.

Per-currency precision comes from ISO 4217 (e.g. JPY = 0 fraction digits). Adopters extending the instrument schema should add explicit precision fields rather than relying on type defaults.

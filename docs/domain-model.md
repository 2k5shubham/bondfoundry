# Domain Model

This document captures the core domain entities and value objects that power BondFoundry. It aims to keep naming and semantics aligned with buy-side fixed-income desks.

## Instruments
Represents bonds and similar fixed-income securities.

| Field | Description |
| --- | --- |
| `isin` | Primary identifier used across trades and positions |
| `issuer` | Legal issuer (e.g., "US Treasury") |
| `currency` | ISO currency code |
| `coupon` | Annual coupon rate as decimal |
| `frequency` | Coupon frequency (`annual`, `semiannual`, `quarterly`, `monthly`) |
| `day_count` | Day-count convention (e.g., `30E/360`, `ACT/ACT`) |
| `issue_date` | Date instrument was issued |
| `maturity_date` | Final maturity date |
| `face_value` | Notional per bond (usually 100) |
| `calendar` | Optional holiday calendar identifier |

Reference data lives in Postgres and can be backed by YAML/JSON files or external APIs.

## Trades
Represents executed transactions that feed positions and risk.

| Field | Description |
| --- | --- |
| `id` | Surrogate key |
| `portfolio_id` | Logical portfolio or fund identifier |
| `isin` | Links to instrument |
| `trade_date` | Execution date |
| `settle_date` | Settlement date |
| `side` | `BUY` or `SELL` |
| `quantity` | Signed quantity in face value units |
| `price` | Executed clean price |
| `currency` | Trading currency |
| `counterparty` | Optional counterparty code |
| `source` | `api`, `csv`, `queue`, etc. |

Trades are immutable once booked; corrections happen via cancel/replace events or adjustment trades.

## Positions
Aggregated view of holdings per portfolio/ISIN/as-of date.

| Field | Description |
| --- | --- |
| `id` | Surrogate key |
| `portfolio_id` | Portfolio reference |
| `isin` | Instrument reference |
| `as_of` | Effective date |
| `quantity` | Net position (positive = long, negative = short) |
| `cost_basis` | Optional weighted average cost |

Positions can be recomputed batch-style during EOD or incrementally updated on trade ingestion.

## Yield Curves & Curve Points
Curves are stored as headers plus individual points.

**Curve**
- `id`, `date`, `currency`, `type` (`PAR`, `ZERO`, `SPOT`), `source` (`ecb`, `ust`, `static_csv`).

**CurvePoint**
- `curve_id`, `term` (years or ISO tenor), `maturity_date`, `rate`.

In memory, curves are materialized into a `YieldCurve` value object that exposes discount factor, zero-rate, and interpolation helpers.

## Cashflows
Generated from instruments and an as-of date.

```python
class Cashflow(BaseModel):
    payment_date: date
    amount: Decimal
    type: Literal["coupon", "principal"]
```

Scheduling respects coupon frequency, day count, business-day adjustments, and accrued interest rules.

## Pricing Outputs
Pricing engines return both clean and dirty prices plus analytics.

```python
class PricingResult(BaseModel):
    isin: str
    as_of: date
    clean_price: Decimal
    dirty_price: Decimal
    accrued_interest: Decimal
    yield_to_maturity: Decimal
```

## Risk Measures
Core risk metrics include:
- `dv01`: Dollar value change for a 1 bp parallel shift.
- `duration`: Modified duration for the instrument.
- `convexity` (optional enhancement).

They are encapsulated as:

```python
class RiskMeasures(BaseModel):
    dv01: Decimal
    duration: Decimal
    scenario_pnl: dict[str, Decimal] | None
```

## Reports
Portfolio-level outputs stored for audit and retrieval.

| Field | Description |
| --- | --- |
| `id` | Surrogate key |
| `portfolio_id` | Portfolio reference |
| `as_of` | Report date |
| `type` | `eod`, `scenario`, `intraday` |
| `payload` | JSON blob summarizing aggregated pricing/risk |
| `status` | `pending`, `running`, `completed`, `failed` |

Child table `report_items` can store per-instrument metrics (price, MV, DV01, duration).

## Jobs & Events
Background work is modeled explicitly for observability.

| Job | Payload | Output |
| --- | --- | --- |
| `run_eod` | `{ portfolio_id, as_of }` | Generates EOD report |
| `run_scenario` | `{ portfolio_id, as_of, shift_spec }` | Scenario comparison |
| `ingest_curve` | `{ provider, date, currency }` | Persists curves |

Job envelopes live in Redis, while job metadata (status, timestamps, errors) is persisted in Postgres for tracing.

## Relationships Snapshot
- Trades reference Instruments by `isin`.
- Positions are derived aggregates of Trades per `(portfolio_id, isin, date)`.
- Pricing uses Instruments + YieldCurves to produce PricingResults.
- RiskMeasures tie back to Positions and PricingResults.
- Reports aggregate RiskMeasures/Positions and link to Jobs for provenance.

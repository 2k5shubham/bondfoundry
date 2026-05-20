# Domain Model

This document captures the core domain entities and value objects that power BondFoundry. It aims to keep naming and semantics aligned with buy-side fixed-income desks.

## Instruments
Represents bonds and similar fixed-income securities.

| Field | Description |
| --- | --- |
| `isin` | Primary identifier used across trades and positions |
| `issuer` | Legal issuer (e.g., "US Treasury") |
| `currency` | ISO currency code |
| `instrument_type` | Type of instrument (see below) |
| `coupon` | Annual coupon rate as decimal (for fixed rate bonds) |
| `frequency` | Coupon frequency (`annual`, `semiannual`, `quarterly`, `monthly`) |
| `day_count` | Day-count convention (e.g., `30E/360`, `ACT/ACT`) |
| `issue_date` | Date instrument was issued |
| `maturity_date` | Final maturity date |
| `face_value` | Notional per bond (usually 100) |
| `calendar` | Optional holiday calendar identifier |
| `reference_rate` | Reference rate for FRNs (`SOFR`, `EURIBOR`, `SONIA`, `ESTR`, `LIBOR`) |
| `spread_bps` | Spread over reference rate in basis points (for FRNs) |

### Instrument Types
BondFoundry supports multiple instrument types:

| Type | Description |
| --- | --- |
| `fixed` | Fixed coupon bond (default) |
| `floating` | Floating Rate Note (FRN) - coupon = reference_rate + spread |
| `zero_coupon` | Zero coupon bond - no periodic coupons |
| `inflation_linked` | Inflation-linked bond - principal and coupons adjusted by CPI |

### Inflation-Linked Bond Fields
For inflation-linked bonds (TIPS, UK Linkers, etc.):

| Field | Description |
| --- | --- |
| `inflation_index` | Index used: `CPI-U`, `HICP`, `RPI`, `CPI-UK` |
| `base_cpi` | Base CPI at issuance for index ratio calculation |
| `index_lag_months` | Lag in months for inflation index (typically 2-3) |
| `deflation_floor` | If true (default), principal cannot fall below face value |

The index ratio is calculated as `current_cpi / base_cpi`. This ratio adjusts both coupon payments and the principal at maturity.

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

### Cashflow Generation by Instrument Type

| Type | Coupon Calculation |
| --- | --- |
| Fixed | `face_value * coupon_rate / payments_per_year` |
| Floating | `face_value * (reference_rate + spread) / payments_per_year` |
| Zero Coupon | No coupons, only principal at maturity |

For FRNs, if no explicit reference rate is provided, a flat forward assumption is used for pricing.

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
- `dv01`: Dollar value change for a 1 bp parallel rate shift.
- `duration`: Modified duration for the instrument.
- `convexity`: Measures curvature of price-yield relationship.
- `spread_dv01` (CS01): Dollar value change for a 1 bp spread widening.
- `key_rate_durations`: Bucket-by-bucket rate sensitivity analysis.

They are encapsulated as:

```python
class KeyRateDuration(BaseModel):
    tenor: Decimal      # Years (e.g., 1, 2, 5, 10, 30)
    duration: Decimal   # Key rate duration at this tenor
    dv01: Decimal       # Dollar value contribution from this tenor

class RiskMeasures(BaseModel):
    dv01: Decimal           # Rate sensitivity
    duration: Decimal       # Modified duration
    convexity: Decimal      # Price-yield curvature
    spread_dv01: Decimal    # Credit spread sensitivity (CS01)
    scenario_pnl: dict[str, Decimal] | None
    key_rate_durations: list[KeyRateDuration] | None  # Bucket analysis
```

### Key Rate Durations
Key rate durations measure sensitivity to rate changes at specific points on the yield curve. Default tenor buckets: 0.5Y, 1Y, 2Y, 3Y, 5Y, 7Y, 10Y, 20Y, 30Y.

The calculation uses triangular interpolation: shifting a single tenor point while adjacent points receive proportionally smaller shifts.

### Spread DV01 (CS01)
Spread DV01 measures the change in value for a 1 basis point change in credit spread. For fixed rate bonds, this is similar to rate DV01. For floating rate notes, spread DV01 is the primary risk measure since rate risk resets with each coupon period.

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

## Orders (OMS Integration)
Orders represent instructions to buy or sell instruments via an Order Management System.

| Field | Description |
| --- | --- |
| `id` | Unique order ID (UUID) |
| `instrument_id` | ISIN or instrument identifier |
| `side` | `buy` or `sell` |
| `quantity` | Order quantity |
| `order_type` | `market`, `limit`, `stop`, `stop_limit` |
| `price` | Limit price (for limit orders) |
| `time_in_force` | `day`, `gtc` (good-til-cancelled), `ioc` (immediate-or-cancel), `fok` (fill-or-kill) |
| `status` | Current order status |
| `filled_quantity` | Quantity filled so far |

### Order Status Lifecycle

```
PENDING -> NEW -> PARTIALLY_FILLED -> FILLED
                        |
                        v
                   CANCELLED / REJECTED / EXPIRED
```

### Execution Reports
Execution reports track order fills and status changes:

```python
class ExecutionReport(BaseModel):
    execution_id: str           # Unique execution ID
    order_id: str               # Reference to order
    status: OrderStatus         # New status after execution
    filled_quantity: Decimal    # Quantity in this fill
    fill_price: Decimal | None  # Price for this fill
    timestamp: datetime         # Execution timestamp
    text: str | None            # Optional message (e.g., rejection reason)
```

## Relationships Snapshot
- Trades reference Instruments by `isin`.
- Positions are derived aggregates of Trades per `(portfolio_id, isin, date)`.
- Pricing uses Instruments + YieldCurves to produce PricingResults.
- RiskMeasures tie back to Positions and PricingResults.
- Reports aggregate RiskMeasures/Positions and link to Jobs for provenance.
- Orders represent pending transactions that may result in Trades upon execution.

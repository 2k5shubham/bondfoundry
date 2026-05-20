# Data Integrations

This document details how BondFoundry connects to external and internal data sources so contributors can implement adapters without referencing other specs.

## Curve Providers

Curve ingestion uses a `CurveProvider` protocol so each vendor implementation can be swapped independently.

```python
class CurveProvider(Protocol):
    async def get_curve(self, date: date, currency: str) -> Optional[YieldCurve]: ...
    async def get_latest_curve(self, currency: str) -> Optional[YieldCurve]: ...
```

### Supported Sources

| Provider | Location | Currencies | Description |
|----------|----------|------------|-------------|
| ECB | `integrations/curve_providers.py` | EUR | European Central Bank AAA-rated government bond yields |
| Mock | `integrations/curve_providers.py` | Any | Synthetic upward-sloping curves for testing |
| Static CSV | `integrations/curve_providers.py` | Any | Load from `examples/data/demo_curves.csv` |

#### ECB Curve Provider

Downloads yield curves from the ECB Statistical Data Warehouse API. Supports standard tenors from 3M to 30Y.

```python
from bondfoundry.integrations import ECBCurveProvider

provider = ECBCurveProvider()
curve = await provider.get_curve(date(2024, 1, 15), "EUR")
```

**Limitations:**
- Only supports EUR currency
- Requires network access to data.ecb.europa.eu
- Data typically available after 17:00 CET

#### Mock Curve Provider

Generates synthetic yield curves with configurable parameters. Useful for testing and demos.

```python
from bondfoundry.integrations import MockCurveProvider

# Default curve (3% base rate, 20bp slope per year)
provider = MockCurveProvider()

# Custom parameters
provider = MockCurveProvider(
    base_rate=Decimal("0.05"),
    slope=Decimal("0.003"),
)

# Create scenario shifts
shifted = provider.with_parallel_shift(Decimal("100"))  # +100bp
steeper = provider.with_steepening(Decimal("0.001"))    # +10bp/year slope
```

#### Static CSV Provider

Loads curves from a CSV file. Format:

```csv
date,currency,term,rate,maturity_date
2024-12-16,EUR,1,0.0340,2025-12-16
2024-12-16,EUR,2,0.0355,2026-12-16
```

```python
from pathlib import Path
from bondfoundry.integrations import StaticCSVCurveProvider

provider = StaticCSVCurveProvider(Path("examples/data/demo_curves.csv"))
curve = await provider.get_curve(date(2024, 12, 16), "EUR")
```

### Market Data Service

The `MarketDataService` coordinates curve ingestion from providers to database:

```python
from bondfoundry.services import MarketDataService

service = MarketDataService(session, default_source="mock")

# Single curve ingestion
result = await service.ingest_curve("EUR", curve_date=date(2024, 1, 15))

# Batch ingestion (multiple currencies)
result = await service.ingest_batch(currencies=["EUR", "USD", "GBP"])

# Date range ingestion
result = await service.ingest_date_range("EUR", date(2024, 1, 1), date(2024, 1, 31))

# Check for stale curves
stale = await service.check_stale_curves(max_age_days=1)
```

### CLI Usage

The `scripts/ingest_curves.py` script provides command-line access:

```bash
# Ingest latest curves using mock provider
uv run python scripts/ingest_curves.py

# Ingest specific currencies
uv run python scripts/ingest_curves.py --currencies EUR USD

# Ingest from ECB (EUR only)
uv run python scripts/ingest_curves.py --source ecb --currencies EUR

# Ingest specific date
uv run python scripts/ingest_curves.py --date 2024-01-15

# Force update existing curves
uv run python scripts/ingest_curves.py --force

# Check for stale curves
uv run python scripts/ingest_curves.py --check-stale

# Auto-refresh stale curves
uv run python scripts/ingest_curves.py --check-stale --auto-refresh
```

### Background Workers

Dramatiq tasks enable scheduled curve ingestion:

```python
from bondfoundry.workers import ingest_curves_task, check_stale_curves_task

# Queue batch ingestion
ingest_curves_task.send(currencies=["EUR", "USD"], source="mock")

# Queue single curve
ingest_curve_task.send(currency="EUR", curve_date="2024-01-15")

# Check and auto-refresh stale curves
check_stale_curves_task.send(max_age_days=1, auto_refresh=True)
```

### Scheduling

For production deployments, schedule curve ingestion via:

1. **Cron job** calling `scripts/ingest_curves.py`
2. **Dramatiq periodic tasks** with APScheduler middleware
3. **External scheduler** (Kubernetes CronJob, Airflow, etc.)

Recommended schedule:
- ECB curves: Daily at 18:00 UTC (after ECB publication)
- Mock curves: On-demand or for testing environments

### Failure Handling

| Scenario | Behavior |
|----------|----------|
| Provider unavailable | Retry with exponential backoff (3 attempts) |
| Invalid data format | Log error, skip curve, continue batch |
| Database error | Transaction rollback, raise exception |
| Partial batch failure | Report success/failure counts |

The service preserves the most recent valid curve when ingestion fails, ensuring pricing operations can continue with cached data.

## Instrument Reference Data
Instrument metadata can originate from multiple formats, all normalized before persistence.

- **YAML/JSON Store:** `examples/data/demo_instruments.yaml` provides bootstrap data. A loader ingests files, validates them with Pydantic, and writes to Postgres.
- **CSV Importer:** Accepts exports from custodians or OMS systems. Endpoint `POST /instruments/bulk-upload` processes files asynchronously for large batches.
- **External APIs (future):** Interface ready for plugging Bloomberg/Refinitiv style services; configuration lives in `config.py`.

Common schema fields: ISIN, issuer, coupon, day count, frequency, face value, issue/maturity dates, optional calendars.

## Trade Ingestion Channels
1. **REST API:** `POST /trades` ingests individual trades. Payload includes portfolio, ISIN, side, quantity, price, trade/settle dates.
2. **CSV Upload:** `POST /trades/upload-csv` accepts multi-trade files. Parsing pipeline handles headers, data normalization, and validation errors per row.
3. **Message Queue:** `messaging.redis_queue` (default) subscribes to trade events for low-latency ingestion. Interfaces allow swapping to Kafka/RabbitMQ by implementing `TradeEventConsumer`.

All ingestion paths converge on shared Pydantic validators and SQLAlchemy repositories, ensuring consistent persistence and auditing.

## Report Distribution
- **REST Retrieval:** `GET /reports/eod` and `GET /reports/{id}` return aggregated JSON for UI/notebooks.
- **File Export (planned):** Background worker can push CSV/XLSX summaries to object storage for downstream systems.

## Sample Data
Located under `examples/data/`:
- `demo_instruments.yaml`
- `demo_trades.csv`
- `demo_curves.csv`

Use these to bootstrap local environments or unit tests without external dependencies.

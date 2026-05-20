# Data Integrations

This document details how BondFoundry connects to external and internal data sources so contributors can implement adapters without referencing other specs.

## Curve Providers
Curve ingestion uses a `CurveProvider` protocol so each vendor implementation can be swapped independently.

```python
class CurveProvider(Protocol):
    def get_curve(self, date: date, currency: str) -> YieldCurve: ...
```

### Supported Sources
- **ECB Yield Curves:** Download public term-structure data via HTTPS, parse maturities (1M–30Y), convert to zero or par rates, and persist as `Curve` + `CurvePoint` rows tagged with `source="ecb"`.
- **US Treasury Par Curve:** Pull daily submissions from the Federal Reserve and normalize maturities similar to ECB.
- **Static CSV Provider:** Read curve points from `examples/data/demo_curves.csv` for offline demos or tests.
- **Mock Provider:** Deterministic curves for unit tests.

### Scheduling
- Market data updater service calls providers daily (e.g., 17:00 local) via APScheduler or cron.
- Each run stores metadata (provider, timestamp, status) for observability.
- Caching ensures the latest good curve remains available if upstream fetch fails.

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

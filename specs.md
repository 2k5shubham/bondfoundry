Cool, let’s turn this into a *real*, integration-heavy project you can point to and say: “this is literally a tiny buy-side fixed income post-trade stack.”

I’ll treat it as a serious OSS project: concrete tech choices, external data, infra, everything.

---

## High-level: what we’re building

**Project:** `BondFoundry`
**Tagline:** Open-source fixed-income post-trade & risk platform.

### Key capabilities

1. **Ingest trades** (CSV / API / message queue).
2. **Ingest/reference market data** (curves, bond definitions from external APIs).
3. **Build curves** and price bonds.
4. **Compute risk** (DV01, duration, scenarios).
5. **Produce EOD reports**.
6. **Expose everything** via:

   * REST API (FastAPI)
   * Optional web UI (React/SvelteKit) + notebooks.

Everything designed to look like a simplified version of what that job spec describes.

---

## Tech stack & actual integrations

### Backend (Python)

* **FastAPI** – main service (enterprise-y, async, OpenAPI docs).
* **SQLAlchemy + Postgres** – trades, instruments, curves, reports.
* **Redis + Dramatiq / RQ** – background jobs (EOD runs, scenario batches).
* **Pydantic** – strong schemas for API + domain DTOs.
* **pytest + coverage + mypy + ruff** – tests, type checking, linting.
* **Celery** is an alternative, but Dramatiq is cleaner and you already like it.

### Data sources / integrations

You want concrete, real-world-ish integrations so this isn’t a toy.

1. **Market data (yield curves / rates)**
   Use *public* free data as proxies, e.g.:

   * ECB yield curves (EU)
   * US Treasury par yield curve (FED)
   * You can:

     * Build a small `market_data` module that fetches, normalises and caches these curves.
     * Schedule daily jobs to pull curves for T-1, T-2 etc.

   Even if you don’t implement *every* provider, design the integration layer with an interface:

   ```python
   class CurveProvider(Protocol):
       def get_curve(self, date: date, currency: str) -> YieldCurve: ...
   ```

   Then have implementations:

   * `EcbCurveProvider`
   * `StaticCsvCurveProvider` (for offline demos)
   * `MockCurveProvider` (for tests)

2. **Instrument reference data**

   In the real world you’d hit Bloomberg/Refinitiv; here:

   * Provide a **pluggable instrument store**:

     * Default: YAML/JSON definitions checked into the repo.
     * Optional: a small integration that can ingest bond info from a CSV exported from somewhere else.

   * Schema like:

     ```yaml
     isin: "US0000000001"
     issuer: "US Treasury"
     currency: "USD"
     coupon: 0.03
     issue_date: 2020-01-01
     maturity_date: 2030-01-01
     frequency: "semiannual"
     day_count: "30E/360"
     face_value: 100.0
     ```

   * Expose an API:

     * `GET /instruments/{isin}`
     * `POST /instruments/bulk-upload`

3. **Trade ingestion**

   Multiple integration paths:

   * **CSV upload via API**

     * `POST /trades/upload-csv` with a file.
     * Parse using `pandas` or `csv` + pydantic validators.
   * **Direct REST API ingestion**

     * `POST /trades` with JSON body.
   * **Message-queue style ingestion**

     * Add a simple **Kafka/RabbitMQ abstraction**, even if in dev you run it in-process.
     * Design an interface:

       ```python
       class TradeEventConsumer(Protocol):
           def start(self): ...
       ```

       so you can later plug in real infra.

---

## Concrete system design

### 1. Services

Split into logical services (could be separate processes or just modules in one repo):

1. **Core Service (`core-api`)**

   * FastAPI app exposing:

     * trade ingestion
     * positions
     * instrument lookup
     * curve management
     * pricing endpoints
   * Talks to Postgres + Redis/queue.

2. **Risk Engine (`risk-worker`)**

   * A worker process running Dramatiq/RQ.
   * Consumes jobs:

     * `run_eod(date)`
     * `run_scenario(date, scenario_spec)`
   * Writes results into `reports` tables.

3. **Market Data Service (`md-service`)**

   * Scheduled tasks for curve ingestion (cron, APScheduler, or just GitHub Action calling API).
   * Normalises and stores curves in DB.

4. **Optional UI Service**

   * A small SvelteKit/React dashboard:

     * show portfolio, DV01, reports
     * call FastAPI backend.

You can keep everything in one monorepo with folders:

* `services/core-api`
* `services/risk-worker`
* `services/market-data`
* `ui/dashboard`

---

## Repo structure (concrete)

```bash
bondfoundry/
  pyproject.toml
  README.md
  .github/
    workflows/
      ci.yml
  src/
    bondfoundry/
      __init__.py
      config.py
      db.py
      logging.py

      domain/
        instruments.py
        curves.py
        cashflows.py
        pricing.py
        risk.py
        portfolio.py
        reports.py

      integrations/
        __init__.py
        market_data/
          base.py         # CurveProvider protocol
          ecb.py          # fetch and parse ECB curves
          static_csv.py   # local CSV-backed curves
        instruments/
          static_store.py  # YAML/JSON-based
        messaging/
          events.py       # trade event models
          redis_queue.py  # Dramatiq/RQ support

      services/
        core_api/
          main.py         # FastAPI app
          routers/
            trades.py
            positions.py
            instruments.py
            curves.py
            pricing.py
            reports.py
        risk_worker/
          worker.py       # defines Dramatiq/RQ tasks
        market_data/
          updater.py      # fetch curves daily

  migrations/
    versions/...

  tests/
    unit/
      test_pricing.py
      test_risk.py
      test_curves.py
    integration/
      test_trade_to_position_flow.py
      test_eod_report_flow.py
    api/
      test_api_trades.py
      test_api_reports.py

  examples/
    data/
      demo_trades.csv
      demo_instruments.yaml
      demo_curves.csv
    notebooks/
      01_bond_pricing.ipynb
      02_yield_curves.ipynb
      03_portfolio_risk.ipynb
```

---

## Domain flows (detailed)

### A. Trade → Position → EOD report

1. **Trade ingestion**

   * `POST /trades/upload-csv`:

     * Validates each row with pydantic `TradeCreate`.
   * Saved in DB as `Trade` rows.

2. **Position calculation**

   * Position = sum of (signed) quantities per (portfolio, ISIN, date).

   * Either:

     * Trigger on trade ingest (event → position update job), or
     * Recompute as part of EOD run.

   * Model examples:

     ```python
     class Trade(Base):
         id: int
         portfolio_id: str
         isin: str
         trade_date: date
         settle_date: date
         quantity: Decimal
         price: Decimal
         side: Literal["BUY", "SELL"]
     ```

     ```python
     class Position(Base):
         id: int
         portfolio_id: str
         isin: str
         as_of: date
         quantity: Decimal   # net
     ```

3. **EOD job**

   * `POST /jobs/eod` with body: `{ "date": "2025-01-15", "portfolio_id": "FUND_A" }`
   * Enqueue `run_eod(portfolio_id, date)` via Dramatiq.

   Worker:

   ```python
   @dramatiq.actor
   def run_eod(portfolio_id: str, as_of: date):
       positions = position_repo.get_positions(portfolio_id, as_of)
       curve = curve_provider.get_curve(as_of, "USD")  # or per-currency

       results = []
       for pos in positions:
           bond = instrument_repo.get_by_isin(pos.isin)
           px, dirty_px, accrued, ytm = price_bond(bond, curve, as_of)
           dv01, duration = bond_dv01(bond, curve, as_of)
           results.append(...)

       report = portfolio_report_builder.build(positions, results)
       report_repo.save(report)
   ```

4. **Report consumption**

   * `GET /reports/eod?date=2025-01-15&portfolio_id=FUND_A` returns JSON:

     ```json
     {
       "portfolio_id": "FUND_A",
       "as_of": "2025-01-15",
       "total_market_value": 12345678.90,
       "total_dv01": 9876.54,
       "by_instrument": [
         {
           "isin": "US0000000001",
           "quantity": 1000000,
           "clean_price": 101.25,
           "dirty_price": 101.80,
           "market_value": 1018000,
           "dv01": 123.4,
           "duration": 7.2
         }
       ]
     }
     ```

   * UI can show this in a nice table and graph.

---

### B. Market data integration (curves)

Concrete flow:

1. **Daily scheduler** (could be a cron job that calls an endpoint or a worker scheduled task):

   * Calls `md-service` to fetch curve data from ECB/whatever.

2. **Parsing & storing**

   * `EcbCurveProvider.fetch_raw(date)` → raw CSV/JSON from the endpoint.
   * `EcbCurveProvider.parse()` → list of `(maturity, rate)`.
   * Convert to internal `YieldCurve` object, persist:

     ```python
     class Curve(Base):
         id: int
         date: date
         currency: str
         type: str  # "ZERO", "PAR"
     ```

     ```python
     class CurvePoint(Base):
         curve_id: int
         maturity_date: date
         rate: Decimal
     ```

3. **Curve usage**

   In pricing functions, your `YieldCurve` factory pulls from DB, interpolates, returns an object with:

   ```python
   class YieldCurve:
       def df(self, t: float) -> Decimal: ...
       def zero_rate(self, t: float) -> Decimal: ...
   ```

---

### C. Scenario analysis integration

Expose:

* `POST /scenarios/parallel-shift` with body:

  ```json
  {
    "portfolio_id": "FUND_A",
    "as_of": "2025-01-15",
    "shift_bps": 50
  }
  ```

Worker:

* Fetch base curve.
* Build a shifted curve by +50 bps.
* Reprice portfolio.
* Return scenario P&L and DV01.

This maps directly to what FI risk teams do.

---

## Making it *obviously* useful

To avoid it looking academic:

1. **Provide a Docker setup**

   * `docker-compose.yml` with:

     * `core-api` (FastAPI)
     * `risk-worker`
     * `postgres`
     * `redis`
     * optional `ui`.

   So someone can:

   ```bash
   docker compose up
   ```

   then:

   * Open Swagger UI at `http://localhost:8000/docs`.
   * Upload sample trades.
   * Run an EOD.
   * View JSON report.

2. **Realistic demo**

   In `examples/demo.md`:

   * Step 1: start stack.
   * Step 2: upload `demo_instruments.yaml`.
   * Step 3: upload `demo_trades.csv`.
   * Step 4: run `POST /jobs/eod`.
   * Step 5: fetch report and see DV01.

3. **Jupyter notebooks**

   For people from quant/analytics background:

   * `intro_to_bond_pricing.ipynb` – uses `bondfoundry.domain.pricing` directly.
   * `portfolio_dv01.ipynb` – compute DV01 from a list of trades.

These notebooks also show you understand the FI language practically, not just in services.

---

## How this teaches “fixed income language” implicitly

By working through this, you *must* implement and thus internalise:

* **Clean vs dirty price** (accrued interest logic).
* **Day count conventions** (Actual/Actual, 30/360 etc).
* **Coupon schedules & cashflows** (semi-annual coupons).
* **Yield curves & discounting**.
* **DV01 / duration** (what they actually mean numerically).
* **Portfolio aggregation & P&L**.
* **Post-trade concepts**: trades, positions, EOD, reports.

Your commit history + code + docs will be one big “yes, I know what fixed income people care about” signal.

---

If you’d like, next step I can:

* Draft the core **domain classes** (`Bond`, `YieldCurve`, `Trade`, `Position`) with type hints.
* Or sketch a first version of the **FastAPI schema + endpoints**, so you could literally start coding from there.


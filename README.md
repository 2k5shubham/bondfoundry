# BondFoundry

**Tagline:** Open-source fixed-income post-trade and risk platform.

BondFoundry is a miniature but realistic buy-side fixed-income post-trade stack. It ingests trades and market data, builds curves, prices bonds, computes risk, and exposes everything through modern APIs and dashboards. The repo is structured as an OSS-quality project you can deploy locally, extend for interviews, or evolve into a full stack.

## Key Capabilities
1. Ingest trades from APIs, CSV uploads, or message queues.
2. Pull and normalize external market data (yield curves, instrument definitions).
3. Build curves and price bonds with clean/dirty pricing and accrued interest.
4. Compute risk measures such as DV01, duration, and scenario shocks.
5. Generate end-of-day (EOD) portfolio reports with per-instrument detail.
6. Expose data via REST APIs, optional UI dashboards, and notebooks.

## Highlights
- Trade ingestion via REST, CSV upload, or message queues
- Market data adapters for public yield curve sources plus pluggable instrument stores
- Pricing and risk engines with DV01, duration, clean/dirty pricing, and scenario support
- FastAPI core service with Postgres persistence, Redis-backed background workers, and typed schemas via Pydantic
- Docker Compose environment, notebooks, and sample data for realistic demos

## Tech Stack
- **Language:** Python 3.11+
- **Frameworks:** FastAPI, SQLAlchemy, Dramatiq/RQ workers, Pydantic
- **Storage:** Postgres for trades/instruments/curves, Redis for queues/cache
- **Tooling:** pytest, coverage, mypy, ruff, pre-commit hooks
- **Optional UI:** React or SvelteKit dashboard plus Jupyter notebooks

## Repository Layout
```
bondfoundry/
  README.md
  docs/
    system-architecture.md
    domain-model.md
    workflows.md
    data-integrations.md
  src/
    bondfoundry/
      domain/
      integrations/
      services/
  migrations/
  tests/
  examples/
  docker-compose.yml
```

## Services Overview
- **Core API** (`services/core_api`): FastAPI app exposing trade ingestion, instrument lookup, curve management, pricing, and report endpoints.
- **Risk Worker** (`services/risk_worker`): Dramatiq/RQ worker running EOD jobs, risk scenarios, and batched calculations.
- **Market Data Updater** (`services/market_data`): Scheduled jobs that fetch and normalize external yield curves, populate the database, and seed caches.
- **Dashboard/UI** (`ui/dashboard`): Optional web client visualizing portfolios, DV01, and reports via the API.

## Data Integrations
- **Yield Curves:** Providers for ECB, US Treasury, or CSV-based static curves behind a common `CurveProvider` protocol; daily sync jobs populate the curve tables.
- **Instrument Store:** YAML/JSON definitions in-repo plus loaders for CSV exports; API endpoints for single lookup and bulk upload.
- **Trades:** REST ingestion, CSV upload endpoint, and abstractions for queue-based ingestion (Kafka/RabbitMQ friendly).

## Local Development
1. Install prerequisites: Docker, Docker Compose, Python 3.11+, Poetry or uv/pip.
2. Clone the repo and copy `.env.example` to `.env`, updating database and Redis URLs as needed.
3. Run `docker compose up --build` to start Postgres, Redis, the API, and workers.
4. Load sample instruments and trades from `examples/data` via the API or CLI helpers.
5. Visit `http://localhost:8000/docs` for interactive OpenAPI docs.

## Testing & Quality
- Unit, integration, and API suites live under `tests/` and run with `pytest`.
- Static analysis via `mypy` and linting via `ruff` are part of CI and pre-commit hooks.
- Coverage targets ensure pricing/risk logic and data integrations remain reliable.

## Roadmap
- Milestone 0: repo/bootstrap (tooling, CI, Docker compose, env config).
- Milestone 1: domain models + persistence.
- Milestone 2: instrument/trade APIs and ingestion flows.
- Milestone 3: market data adapters and curve engine.
- Milestone 4: pricing + risk calculations.
- Milestone 5: EOD and scenario workflows.
- Milestone 6+: UX layer, production hardening, stretch analytics.

Full milestone breakdown lives in `docs/roadmap.md`.

Each milestone is complete only when new functionality ships with descriptive documentation (README, docs/, runbooks) and accompanying unit/integration tests.

For deeper architectural details (architecture, domain, workflows, data integrations), see the documents in `docs/`.

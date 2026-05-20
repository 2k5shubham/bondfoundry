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
- **Frameworks:** FastAPI, SQLAlchemy, Dramatiq/RQ worker, Pydantic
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

## API Endpoints

All endpoints are prefixed with `/api/v1`. Interactive documentation at `http://localhost:8000/docs`.

| Resource | Endpoints | Description |
|----------|-----------|-------------|
| Instruments | `GET/POST /instruments/` | Manage bond reference data |
| Trades | `GET/POST /trades/` | Trade ingestion and history |
| Positions | `GET /positions/` | Portfolio position queries |
| Curves | `GET/POST /curves/` | Yield curve management |
| Pricing | `POST /pricing/price`, `/risk`, `/scenario` | Bond pricing and risk |
| Reports | `GET/POST /reports/` | EOD valuations and scenarios |

## Services Overview
- **Core API**: FastAPI app exposing trade ingestion, instrument lookup, curve management, pricing, and report endpoints.
- **Risk Worker**: Dramatiq worker running EOD jobs, risk scenarios, and batched calculations.
- **Market Data Updater**: Scheduled jobs that fetch and normalize external yield curves, populate the database, and seed caches.
- **Dashboard/UI** (planned): Optional web client visualizing portfolios, DV01, and reports via the API.

## Data Integrations
- **Yield Curves:** Providers for ECB, US Treasury, or CSV-based static curves behind a common `CurveProvider` protocol; daily sync jobs populate the curve tables.
- **Instrument Store:** YAML/JSON definitions in-repo plus loaders for CSV exports; API endpoints for single lookup and bulk upload.
- **Trades:** REST ingestion, CSV upload endpoint, and abstractions for queue-based ingestion (Kafka/RabbitMQ friendly).

## Learning Resources

New to fixed income or BondFoundry? Start with the learning documentation in `docs/learning/`:

| Document | Description |
|----------|-------------|
| [Architecture Overview](docs/learning/architecture-overview.md) | System layers, data flow, and design decisions |
| [Domain Concepts](docs/learning/domain-concepts.md) | Bonds, yield curves, pricing, DV01, duration explained |
| [API Tutorial](docs/learning/api-tutorial.md) | Hands-on examples with curl commands |
| [Developer Guide](docs/learning/developer-guide.md) | Setup, contributing, testing patterns |
| [Glossary](docs/learning/glossary.md) | A-Z reference of fixed income terms |

## Local Development
1. Install prerequisites: Docker, Docker Compose, Python 3.11+, uv.
2. Clone the repo and copy `.env.example` to `.env`, updating database and Redis URLs as needed.
3. Run `docker compose up --build` to start Postgres, Redis, the API, and workers.
4. Load sample instruments and trades from `examples/data` via the API or CLI helpers.
5. Visit `http://localhost:8000/docs` for interactive OpenAPI docs.

## Testing & Quality
- Unit, integration, and API suites live under `tests/` and run with `pytest`.
- Static analysis via `mypy` and linting via `ruff` are part of CI and pre-commit hooks.
- Coverage targets ensure pricing/risk logic and data integrations remain reliable.

## Roadmap

| Milestone | Description | Status |
|-----------|-------------|--------|
| M0 | Repository Foundation | ✅ Complete |
| M1 | Domain & Persistence Layer | ✅ Complete |
| M2 | Trade & Instrument APIs | ✅ Complete |
| M3 | Market Data & Curve Engine | ✅ Complete |
| M4 | Pricing & Risk Engine | ✅ Complete |
| M5 | EOD & Scenario Workflows | ✅ Complete |
| M6 | User Experience Layer | ✅ Complete |
| M7 | Production Hardening | ✅ Complete |

Full milestone breakdown lives in `docs/roadmap.md`.

Each milestone is complete only when new functionality ships with descriptive documentation (README, docs/, runbooks) and accompanying unit/integration tests.

For deeper architectural details (architecture, domain, workflows, data integrations), see the documents in `docs/`.

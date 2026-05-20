# System Architecture

BondFoundry is organized as a modular monorepo containing services, workers, and integrations that together deliver a fixed-income post-trade and risk platform. This document drills down into each component and shows how they fit together.

## Component Map
1. **Core API Service**
   - FastAPI application.
   - Hosts REST endpoints for trades, instruments, curves, pricing, positions, and reports.
   - Exposes OpenAPI schema for SDK generation or UI consumption.
2. **Risk Worker Service**
   - Dramatiq/RQ worker process.
   - Consumes background jobs (EOD, scenarios, curve builds).
   - Performs CPU-heavy pricing and risk calculations, persisting outputs to Postgres.
3. **Market Data Updater**
   - Scheduled job runner or lightweight service.
   - Fetches yield curves from public providers, normalizes data, and stores curve points.
4. **Optional UI / Notebook Layer**
   - React/SvelteKit dashboard or Jupyter notebooks.
   - Consumes Core API endpoints for visualization and exploratory analysis.

## Data Stores & Messaging
- **Postgres** holds transactional state: trades, instruments, curve definitions, positions, risk reports, audit metadata.
- **Redis** acts as both cache and message broker for Dramatiq/RQ queues, enabling asynchronous workflows without tight coupling.
- **Object storage (optional)** for large uploads (e.g., CSV archives) if needed later.

## Integrations Layer
- `market_data` adapters implement a `CurveProvider` protocol so new vendors (ECB, US Treasury, static CSV) can be plugged in without touching pricing logic.
- `instruments` adapters load reference data from YAML/JSON, CSV, or external APIs.
- `messaging` adapters abstract queue implementations, allowing local in-process queues during development and Kafka/RabbitMQ in production.

## Request & Job Flow
```
[Client/UI] --> [FastAPI Core] --> [Postgres]
                          \
                           --> [Redis Queue] --> [Risk Worker] --> [Postgres]
```
- Synchronous requests (trade upload, quote, report fetch) hit FastAPI.
- Long-running tasks (EOD risk, scenarios, daily curve ingestion) are enqueued and executed by workers.
- Results are materialized back into Postgres tables for later retrieval.

## Deployment Topology
- **Local:** Docker Compose orchestrates Postgres, Redis, the Core API, Risk Worker, and optional UI/market-data containers.
- **CI/CD:** GitHub Actions (or similar) run linting, typing, tests, and build images. Deployments can push containers to a registry and trigger infra pipelines.
- **Production Considerations:**
  - Horizontal scaling of API and worker separately.
  - Managed Postgres/Redis instances.
  - Observability via Prometheus/Grafana or hosted alternatives.
  - Secrets managed through environment variables or vault tooling.

## Configuration & Secrets
- Centralized `config.py` reads environment variables (database URL, Redis URL, API keys for curve providers).
- `.env.example` documents required variables for local development.
- Providers requiring credentials (if ever added) should use dedicated secret names to allow per-provider configuration.

## Security & Compliance Hooks
- Role-based auth can be layered onto FastAPI routers (e.g., API tokens, OAuth).
- Audit tables and change logs allow downstream compliance teams to trace data lineage.
- Background jobs log inputs/outputs for reproducibility.

## Failure Modes & Resilience
- Failed jobs are retried with exponential backoff; poison queues are monitored.
- Curve ingestion caches last-good data, so pricing remains available if a provider is temporarily down.
- Database migrations use Alembic to maintain schema consistency.

## Extensibility Notes
- Add new curve providers by implementing the protocol and registering with dependency injection.
- Additional risk measures (convexity, spread DV01) can be layered in the pricing/risk domain modules without touching API contracts.
- Alternate messaging layers (Kafka, AWS SQS) can be bound to the same job interfaces for larger deployments.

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

### Local Development
Docker Compose orchestrates Postgres, Redis, the Core API, Risk Worker, and optional UI/market-data containers.

```bash
docker compose up -d postgres redis
uv run uvicorn bondfoundry.main:app --reload
```

### Production - Docker Compose
Use `docker-compose.prod.yml` for production deployments:

```bash
docker compose -f docker-compose.prod.yml up -d
```

Features:
- **Nginx reverse proxy** with TLS termination, rate limiting, security headers
- **API replicas** (default: 2) with resource limits
- **Worker replicas** (default: 2) for background job processing
- **PostgreSQL** with production tuning (connection limits, WAL settings)
- **Redis** with persistence (AOF + RDB snapshots)
- **Migration service** profile for running Alembic upgrades

### Production - Kubernetes
Kubernetes manifests in `deploy/kubernetes/` with Kustomize overlays:

```bash
# Staging deployment
kubectl apply -k deploy/kubernetes/overlays/staging

# Production deployment
kubectl apply -k deploy/kubernetes/overlays/production
```

Features:
- **Kustomize overlays** for staging/production configuration
- **Network policies** restricting pod-to-pod communication
- **Pod disruption budgets** ensuring minimum availability
- **Horizontal Pod Autoscaler** for API scaling
- **Migration Job** for database schema updates
- **ServiceMonitor** for Prometheus metrics scraping

### CI/CD
GitHub Actions (or similar) run linting, typing, tests, and build images. Deployments can push containers to a registry and trigger infra pipelines.

### Production Considerations
- Horizontal scaling of API and worker separately
- Managed Postgres/Redis instances (RDS, ElastiCache, Cloud SQL)
- Observability via Prometheus/Grafana or hosted alternatives
- Secrets managed through:
  - Environment variables
  - Kubernetes Secrets
  - External Secrets Operator (AWS Secrets Manager, HashiCorp Vault)
  - Sealed Secrets for GitOps

## Configuration & Secrets
- Centralized `config.py` reads environment variables (database URL, Redis URL, API keys for curve providers).
- `.env.example` documents required variables for local development.
- Providers requiring credentials (if ever added) should use dedicated secret names to allow per-provider configuration.
- **Production validation**: Settings are validated on startup in production mode:
  - `SECRET_KEY` must be changed from default (minimum 32 characters)
  - `CORS_ORIGINS` cannot be wildcard (`*`)
  - `AUTH_ENABLED` must be `true`
  - `API_KEYS` must be configured

## Security & Compliance Hooks

### Authentication & Authorization
- **API Key Authentication**: Requests require `X-API-Key` header with valid key
- Keys configured via `API_KEYS` environment variable (comma-separated)
- Health and metrics endpoints excluded from authentication
- Production mode enforces authentication on all other endpoints

### Security Headers
The `SecurityHeadersMiddleware` adds protection headers to all responses:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Content-Security-Policy: default-src 'self'` (relaxed for docs pages)
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy` restricting browser features

### Rate Limiting
- Per-IP rate limiting with configurable requests per minute
- Rate limit headers returned: `X-RateLimit-Limit`, `X-RateLimit-Remaining`
- Health endpoints excluded from rate limiting
- Configurable via `RATE_LIMIT_ENABLED` and `RATE_LIMIT_RPM`

### CORS Configuration
- Origins configured via `CORS_ORIGINS` environment variable
- Credentials only allowed with explicit origin list (not wildcard)
- Restricted methods and headers in production

### Input Validation
- File upload size limits (`MAX_UPLOAD_SIZE_MB`, default 10MB)
- CSV row limits (`MAX_CSV_ROWS`, default 10,000 rows)
- Content-type validation for uploads
- Generic error messages in production (no stack traces)

### Audit & Compliance
- Correlation ID tracking via `X-Correlation-ID` header
- Structured JSON logging with request context
- Audit tables and change logs for data lineage
- Background jobs log inputs/outputs for reproducibility

## Failure Modes & Resilience
- Failed jobs are retried with exponential backoff; poison queues are monitored.
- Curve ingestion caches last-good data, so pricing remains available if a provider is temporarily down.
- Database migrations use Alembic to maintain schema consistency.

## Extensibility Notes
- Add new curve providers by implementing the protocol and registering with dependency injection.
- Additional risk measures (convexity, spread DV01) can be layered in the pricing/risk domain modules without touching API contracts.
- Alternate messaging layers (Kafka, AWS SQS) can be bound to the same job interfaces for larger deployments.

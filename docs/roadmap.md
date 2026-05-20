# Roadmap

This roadmap outlines the path from initial scaffolding to a fully functional BondFoundry deployment. Each milestone lists goals, major deliverables, and dependencies so contributors can coordinate workstreams. Every milestone must land with updated documentation (README, docs/ guides, changelog snippets) and unit/integration tests that cover the newly introduced functionality; regressions or undocumented behavior are considered incomplete work.

## Status Summary

| Milestone | Status | Progress |
|-----------|--------|----------|
| M0 - Repository Foundation | Complete | 100% |
| M1 - Domain & Persistence Layer | Complete | 100% |
| M2 - Trade & Instrument APIs | Complete | 100% |
| M3 - Market Data & Curve Engine | Complete | 100% |
| M4 - Pricing & Risk Engine | Complete | 100% |
| M5 - End-of-Day & Scenario Workflows | Complete | 100% |
| M6 - User Experience Layer | Complete | 100% |
| M7 - Production Hardening | Complete | 100% |

## Milestone 0 – Repository Foundation
**Goals**
- Establish tooling, CI, and baseline config.

**Deliverables**
- `pyproject.toml`, dependency management (uv).
- Pre-commit hooks (ruff, mypy).
- GitHub Actions running lint, type check, tests.
- `docker-compose.yml` wiring Postgres, Redis, API, worker placeholders.
- `.env.example` with documented configuration variables.
- Contributor guide documenting setup, commands, and testing strategy.
- Smoke tests verifying container/services start and health probes respond.

**Dependencies:** None.

## Milestone 1 – Domain & Persistence Layer
**Goals**
- Model core entities and create database schemas.

**Deliverables**
- SQLAlchemy models + Alembic migrations for instruments, trades, positions, curves, reports, jobs.
- Domain modules for instruments, cashflows, curves, pricing primitives, risk metrics (interfaces + stubs).
- Repository and service abstractions (CRUD, lookups, aggregations).
- Unit tests covering domain math and schema invariants.
- ADR or design notes explaining modeling choices and assumptions.

**Dependencies:** Milestone 0.

## Milestone 2 – Trade & Instrument APIs
**Goals**
- Enable booking trades and managing instrument reference data.

**Deliverables**
- FastAPI routers for instruments (`GET`, `POST`, bulk upload).
- Trade ingestion endpoints (REST, CSV upload) with validation and persistence.
- Basic position aggregation (synchronous or simple job) triggered on trade inserts.
- Sample data loaders (CLI or scripts) to seed instruments/trades.
- Integration tests for API flows.
- API documentation (OpenAPI examples, docs/workflows updates).

**Dependencies:** Milestone 1.

## Milestone 3 – Market Data & Curve Engine
**Goals**
- Pull external yield curves and expose them to pricing logic.

**Deliverables**
- `CurveProvider` protocol plus implementations (ECB, static CSV, mock).
- Market data updater service/worker with scheduling hooks.
- Curve interpolation utilities and caching helpers.
- API endpoints for fetching curves and triggering ingestion runs.
- Tests verifying parsing accuracy and DB persistence.
- Data integration guide describing provider configuration, failure handling, and local demo data.

**Dependencies:** Milestone 2.

## Milestone 4 – Pricing & Risk Engine
**Goals**
- Produce clean/dirty prices and core risk metrics.

**Deliverables**
- Pricing functions tying instruments + curves + cashflows.
- DV01/duration calculators with unit coverage.
- FastAPI endpoints for ad-hoc pricing requests.
- Worker tasks for reusable pricing routines.
- Extensive unit tests for pricing/risk formulas plus doctest-style examples in docs/notebooks.

**Dependencies:** Milestone 3.

## Milestone 5 – End-of-Day & Scenario Workflows
**Goals**
- Automate portfolio valuation and reporting.

**Deliverables**
- Dramatiq/RQ tasks `run_eod`, `run_scenario` with retry logic.
- Report persistence (header + items) and retrieval endpoints.
- Scenario APIs (parallel shift, custom shocks) with result storage.
- Workflow tests covering trade→position→report.
- Runbooks documenting operational procedures and troubleshooting steps.

**Dependencies:** Milestone 4.

## Milestone 6 – User Experience Layer
**Goals**
- Deliver user-friendly consumption paths.

**Deliverables**
- Swagger/OpenAPI polish (tags, examples, response schemas).
- Optional UI dashboard (React/SvelteKit) showing portfolios, DV01, scenario results.
- Jupyter notebooks demonstrating pricing, curve analytics, and risk workflows.
- CLI helpers for batch ingestion/reporting.
- UX documentation (screenshots, notebook READMEs) and front-end/unit tests.

**Dependencies:** Milestone 5.

## Milestone 7 – Production Hardening
**Goals**
- Make the stack reliable for demos or light production.

**Deliverables**
- Observability: structured logging, metrics, tracing.
- Authorization/authentication (API keys, RBAC skeleton).
- Data retention policies, archival jobs, S3 export for reports.
- Load/performance testing scripts and tuning (connection pooling, batching).
- Deployment guides (Kubernetes manifests or Terraform stubs) and CI artifacts.
- Operational documentation (runbooks, SLA notes) plus automated regression/performance test suites.

**Dependencies:** Milestone 6.

## Stretch Enhancements

| Enhancement | Status | Progress |
|-------------|--------|----------|
| Additional Risk Analytics | Complete | 100% |
| Non-Vanilla Instruments | Complete | 100% |
| Alternative Messaging | Complete | 100% |
| OMS/EMS Integration | Complete | 100% |
| Production Deployment | Complete | 100% |

### Additional Risk Analytics
**Status: Complete**

- ✅ Convexity calculation and API exposure
- ✅ Spread DV01 (CS01) calculation in risk engine
- ✅ Enhanced RiskMeasures entity with spread_dv01
- ✅ Updated pricing/risk API to return all metrics
- ✅ Key Rate Durations (bucket-by-bucket analysis with triangular interpolation)
- ✅ Customizable KRD tenor buckets (0.5Y, 1Y, 2Y, 3Y, 5Y, 7Y, 10Y, 20Y, 30Y)

Future enhancements:
- Effective Duration for callable bonds

### Non-Vanilla Instruments
**Status: Complete**

Floating Rate Notes (FRNs):
- ✅ InstrumentType enum (FIXED, FLOATING, ZERO_COUPON, INFLATION_LINKED)
- ✅ ReferenceRate enum (SOFR, EURIBOR, SONIA, ESTR, LIBOR)
- ✅ spread_bps field for FRN spread over reference rate
- ✅ Cashflow engine modifications for floating rate coupons
- ✅ FRN coupon calculation (reference_rate + spread)

Zero Coupon Bonds:
- ✅ Zero coupon bond support in cashflow engine
- ✅ No periodic coupons, only principal at maturity

Inflation-Linked Bonds:
- ✅ InflationIndex enum (CPI-U, HICP, RPI, CPI-UK)
- ✅ base_cpi field for index ratio calculation
- ✅ index_lag_months for inflation index lag
- ✅ deflation_floor to protect principal
- ✅ Cashflow adjustment by index ratio (current_cpi / base_cpi)
- ✅ Accrued interest adjustment for inflation
- ✅ Database migration for inflation-linked fields

### Alternative Messaging
**Status: Complete**

- ✅ Kafka backend support (`messaging/kafka_backend.py`)
- ✅ AWS SQS backend support (`messaging/sqs_backend.py`)
- ✅ Redis backend support (`messaging/redis_backend.py`)
- ✅ Factory pattern for backend selection
- ✅ Protocol-based interface for extensibility

### OMS/EMS Integration
**Status: Complete**

- ✅ Order dataclass with lifecycle management
- ✅ OrderAdapter protocol for different OMS systems
- ✅ SimulatorOrderAdapter for testing
- ✅ RESTOrderAdapter for HTTP-based OMS
- ✅ Factory pattern (`get_adapter()`) for adapter instantiation
- ✅ Execution report handling and position tracking

Future enhancements:
- FIX protocol adapter (QuickFIX/n integration)
- Real-time market data feeds

### Production Deployment
**Status: Complete**

- ✅ Docker Compose production configuration (`docker-compose.prod.yml`)
- ✅ Nginx reverse proxy with TLS termination (`nginx.conf`)
- ✅ Kubernetes manifests with Kustomize overlays
- ✅ Network policies for pod-to-pod security
- ✅ Pod disruption budgets for availability
- ✅ Database migration job for Kubernetes
- ✅ Security headers middleware
- ✅ API key authentication with production validation
- ✅ Rate limiting middleware
- ✅ Production configuration validation (secrets, CORS, auth required)

Contributors can work within milestones in parallel when dependencies allow; each item should land with documentation updates and automated tests that demonstrate the feature end-to-end.

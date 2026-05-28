---
description: Engine REST API reference — / api/v1 endpoints exposed by bondfoundry-engine.
---

# REST API

Mounted at `/api/v1` on `bondfoundry-engine` (port `BONDFOUNDRY_ENGINE_REST_PORT`, default 8000). Same auth as the agent — OIDC bearer, signed-cookie sessions, or header-trust.

| Method | Path | Purpose |
|---|---|---|
| GET, POST | `/instruments/` | List + create bond reference data |
| GET | `/instruments/{isin}` | Get one bond |
| GET, POST | `/trades/` | List + book trades (tenant + portfolio scoped) |
| POST | `/trades/upload` | CSV bulk upload |
| GET | `/positions/` | List positions by portfolio |
| GET, POST | `/curves/` | List + create curves |
| POST | `/curves/ingest` | Ingest from a provider |
| POST | `/pricing/price` | Single-bond pricing |
| POST | `/pricing/risk` | DV01 + duration + convexity |
| POST | `/pricing/scenario` | P&L under a shock |
| POST | `/pricing/batch` | Many bonds |
| POST | `/pricing/shift-ladder` | Fan of parallel shifts |
| GET, POST | `/reports/` | EOD + scenario reports |
| GET | `/healthz` | Liveness + dependency checks |
| GET, POST | `/auth/*` | SSO routes from `bondfoundry-authlib` |

Interactive docs at `/docs` (Swagger) and `/redoc`.

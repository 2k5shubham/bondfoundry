# bondfoundry-engine

> Self-hosted fixed-income pricing, risk, curves, trades, and positions — with a built-in Model Context Protocol (MCP) server so AI agents and humans hit the same governance gate.

[![PyPI](https://img.shields.io/pypi/v/bondfoundry-engine.svg)](https://pypi.org/project/bondfoundry-engine/)
[![Python](https://img.shields.io/pypi/pyversions/bondfoundry-engine.svg)](https://pypi.org/project/bondfoundry-engine/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FINOS AIGF v2.0](https://img.shields.io/badge/FINOS-AIGF%20v2.0-blue)](https://air.finos.org/)

**Docs**: <https://docs.esploro.group/bondfoundry/> · **Source**: <https://github.com/esploro-group/bondfoundry> · **Issues**: <https://github.com/esploro-group/bondfoundry/issues>

## What is this?

`bondfoundry-engine` is the **book of record** for a buy-side fixed-income operation: bond pricing (clean/dirty, accrued, yield), risk (DV01, key-rate durations, convexity), curve ingestion (ECB, UST, BVAL, Refinitiv, CSV), trade booking, position aggregation, scenarios and stress tests. It is built with FastAPI, SQLAlchemy 2, and Postgres, with an optional QuantLib backend for vanilla bonds, callables, floating-rate notes, and inflation-linked instruments.

It also ships a **Model Context Protocol (MCP) server** in the same process. Any state-changing tool call — whether issued by an LLM agent, a FIX gateway, or a human REST client — passes through the [`bondfoundry-policy`](https://pypi.org/project/bondfoundry-policy/) gate before it touches the database. Append-only Postgres audit triggers, hash-chained for tamper evidence, make the engine the SOX-relevant system of record for trades and positions.

## Install

> **Not installable from PyPI yet.** The 0.3.0 release on PyPI depends on packages that
> were never uploaded, so `pip install` fails
> ([#4](https://github.com/esploro-group/bondfoundry/issues/4)). Until a working release
> is out, use a clone of the repository:
>
> ```bash
> git clone https://github.com/esploro-group/bondfoundry
> cd bondfoundry
> uv sync --all-extras --all-packages
> ```
>
> Once a release is published, these commands will work:

```bash
pip install bondfoundry-engine
# or
uv add bondfoundry-engine
```

Optional extras:

```bash
pip install "bondfoundry-engine[quantlib]"  # QuantLib pricing backend
pip install "bondfoundry-engine[otel]"      # OpenTelemetry traces, metrics, instrumentation
```

## Quickstart

```bash
export DATABASE_URL=postgresql+asyncpg://user:pass@localhost/bondfoundry
export BONDFOUNDRY_POLICY_PATH=config/policy.yaml

bondfoundry-seed              # load reference data
bondfoundry-engine            # FastAPI on :8000
bondfoundry-mcp               # MCP server on :8001 (separate process)
```

Then:

```bash
curl http://localhost:8000/api/v1/instruments | jq .
curl -X POST http://localhost:8000/api/v1/pricing/clean \
    -H 'content-type: application/json' \
    -d '{"isin": "US912828ZT06", "as_of": "2026-06-08"}'
```

## Use cases

- **Self-hosted bond pricing & risk** — DV01, KRD, convexity, scenarios, FX conversion (USD/EUR/GBP/JPY/CHF) without vendor lock-in.
- **Governance-first MCP server** — expose pricing, risk, and trade-booking tools to LLM agents that route through a policy gate and HITL approval queue.
- **Append-only trade book** — every mutation captured by Postgres triggers and replayable via a hash-chain audit log.
- **Curve ingestion** — pull from ECB / UST / Bloomberg BVAL / Refinitiv / CSV sources and produce internal interpolated curves.
- **Distributed worker plane** — `bondfoundry-control-plane` and `bondfoundry-worker` run heavy jobs (batch revalue, position roll, stress sweeps) on the same domain code.

## CLI

| Command | Purpose |
|---|---|
| `bondfoundry-engine` | FastAPI REST API on port `BONDFOUNDRY_ENGINE_REST_PORT` (default 8000). |
| `bondfoundry-mcp` | MCP server on `BONDFOUNDRY_ENGINE_MCP_PORT` (default 8001). |
| `bondfoundry-control-plane` | Fastworker control plane for distributed worker management. |
| `bondfoundry-worker` | Worker subprocess for background jobs (revalue, stress, batch). |
| `bondfoundry-seed` | Seed the database with reference instruments and curves. |

## Configuration

Key environment variables — see the docs for the full list.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Postgres URL (asyncpg dialect). |
| `BONDFOUNDRY_POLICY_PATH` | YAML policy file loaded into [`bondfoundry-policy`](https://pypi.org/project/bondfoundry-policy/). |
| `BONDFOUNDRY_AUTH_BACKEND` | `header-trust` (proxied) or `oidc` (standalone). See [`bondfoundry-authlib`](https://pypi.org/project/bondfoundry-authlib/). |
| `BONDFOUNDRY_SESSION_SECRET` | Signed-cookie secret (rotate to invalidate all sessions). |
| `BONDFOUNDRY_ENGINE_REST_PORT` | REST port (default `8000`). |
| `BONDFOUNDRY_ENGINE_MCP_PORT` | MCP port (default `8001`). |
| `REDIS_URL` | Cache + rate limiter backend. |

## Where it fits

`bondfoundry-engine` is the core service. It depends on [`bondfoundry-policy`](https://pypi.org/project/bondfoundry-policy/) and [`bondfoundry-authlib`](https://pypi.org/project/bondfoundry-authlib/). It is called by the agent service ([`bondfoundry-agent`](https://pypi.org/project/bondfoundry-agent/)) over MCP, by the FIX gateway ([`bondfoundry-fix`](https://pypi.org/project/bondfoundry-fix/)) over MCP, and by humans/REST clients over REST.

## Compliance

Append-only audit log designed against SOC 2 Type 2, SR 11-7 (US model risk), MAR (EU market abuse), SEC Rule 17a-4 (broker-dealer records), FCA SYSC 19F.2 (SMR actor-id preservation), FINOS AIGF v2.0.

## Links

- Documentation: <https://docs.esploro.group/bondfoundry/>
- Source: <https://github.com/esploro-group/bondfoundry>
- Issues: <https://github.com/esploro-group/bondfoundry/issues>
- Changelog: <https://github.com/esploro-group/bondfoundry/blob/main/ROADMAP.md>

## License

MIT — see [LICENSE](./LICENSE).

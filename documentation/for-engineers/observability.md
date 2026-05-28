---
description: End-to-end OpenTelemetry tracing across BondFoundry services with correlation_id join to the audit chain.
---

# Observability — end-to-end OpenTelemetry

Every BondFoundry service runs the same `bondfoundry.observability`
initialiser. When `OTEL_EXPORTER_OTLP_ENDPOINT` is set, traces flow to
Jaeger / Tempo / Honeycomb / any OTLP collector; when unset, the
initialiser is a no-op so dev environments stay quiet.

## Services instrumented

| Service | OTel service.name |
|---|---|
| Engine REST | `bondfoundry-engine-rest` |
| Engine MCP | `bondfoundry-engine-mcp` |
| Agent | `bondfoundry-agent` |
| FIX acceptor | `bondfoundry-fix-acceptor` |
| Notifications dispatcher | `bondfoundry-notifications` |
| Fastworker control plane | inherits from the REST service that boots it |

## Propagation

The OTel SDK injects W3C `traceparent` (and `tracestate`) on every
outbound `httpx` request automatically. Inbound FastAPI handlers
extract the same headers, so a request that starts in the agent
flows through the engine MCP, the engine REST handler, fastworker
jobs, and notifications dispatch under a single trace.

```
agent /chat  ─traceparent──>  engine /mcp/tools/call  ─traceparent──>  engine REST  ─traceparent──>  worker
        \                                                                                              /
         \────────────────────── single trace_id ─────────────────────────────────────────────────────/
```

## correlation_id ↔ trace_id

Every audit row carries `correlation_id`. When OTel is active, the
gate writes the active span's `trace_id` (hex) into the column. So:

- Find any trace from the Jaeger UI; copy the trace_id
- `SELECT * FROM audit_events WHERE correlation_id = '<trace_id>';`
- The audit row + trace tree show the same flow from opposite angles.

When OTel is disabled, `correlation_id` falls back to `local-<uuid4>` —
never null, so historical queries still work.

## Enabling

```bash
# Install the OTel extras on the engine package
uv sync --extra otel

# Point at a collector
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
export OTEL_TRACE_SAMPLE_RATIO=1.0  # adjust in prod

# Or bring up the bundled Jaeger via the optional profile
docker compose --profile otel up jaeger
```

Open Jaeger at <http://localhost:16686>. Submit a chat request through
the agent — the resulting trace shows the FastAPI span at the top,
the MCP call as a child, the engine REST + database queries inside.

## What gets traced

- FastAPI request/response lifecycle (status code, route, headers)
- Every `httpx.AsyncClient` call (URL, status, duration)
- Every SQLAlchemy statement (statement digest, duration) — optional, off by default
- Custom spans wrapping the policy gate, audit-chain writes, and approval rendering
- The agent loop's per-turn spans (model id, token counts, tool calls)

## Sampling

Defaults to 100% in dev (`OTEL_TRACE_SAMPLE_RATIO=1.0`). For prod,
drop to `0.1` or rely on the tail-based sampling in your collector.

## FINOS AIGF coverage

OTel-flavored tracing reinforces AIR-DET-21 (decision audit) — the
trace tree is the runtime equivalent of the audit chain and can be
exported into an evidence pack via `bondfoundry-finos evidence-pack`.
The `correlation_id` join makes it possible to answer "what was the
agent thinking when it proposed this trade?" by going trace → tool
call → MCP call → policy decision → audit row in one click.

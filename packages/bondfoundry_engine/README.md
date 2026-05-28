# bondfoundry-engine

The BondFoundry engine — fixed-income pricing, risk analytics, curve management, trade ingestion, position aggregation, and the MCP server that exposes them.

This package owns the SOX-relevant book of record. It runs two ASGI apps under one Uvicorn process:

- **`:8000`** — REST API (`/api/v1/...`) for direct programmatic use and the docs UI
- **`:8001`** — MCP server (`/mcp`) that the agent service calls into

The fastworker control plane and worker subprocesses run from the same package so they share the engine's domain code.

See [`/documentation/for-engineers/`](../../documentation/for-engineers/) for architecture detail.

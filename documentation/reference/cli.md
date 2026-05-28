---
description: BondFoundry CLI reference — every console script across the workspace.
---

# CLI reference

Installed by `uv sync --all-packages`:

| Script | Package | Purpose |
|---|---|---|
| `bondfoundry-engine` | engine | Run the REST API on `:8000` |
| `bondfoundry-mcp` | engine | Run the MCP server on `:8001` |
| `bondfoundry-control-plane` | engine | Run the fastworker control plane |
| `bondfoundry-worker` | engine | Run one fastworker subworker |
| `bondfoundry-seed` | engine | Seed the demo tenant + portfolio + user (idempotent) |
| `bondfoundry-agent` | agent | Run the agent service on `:9000` |
| `bondfoundry-eval` | eval | Run a battery against a live agent (`bondfoundry-eval run --help`) |

Make targets:

| Target | Action |
|---|---|
| `make demo` | `docker compose up --build` |
| `make test` | `uv run pytest -q` |
| `make lint` | `ruff check + format check` |
| `make typecheck` | `mypy --strict packages/*/src` |
| `make migrate` | `alembic upgrade head` |
| `make seed` | run `bondfoundry-seed` |
| `make eval` | run the bundled batteries against a live agent |
| `make docs` | `mkdocs build --strict` |
| `make docs-serve` | mkdocs dev server on :8002 |

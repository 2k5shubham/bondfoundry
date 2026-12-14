# Quick start

Two supported paths: a Docker compose demo and a local `uv`
development workflow.

## Docker compose (60-second demo)

```bash
cp .env.example .env
python3 -c "import secrets; print('BONDFOUNDRY_SESSION_SECRET=' + secrets.token_hex(32))" >> .env
echo "BONDFOUNDRY_NOTIFICATIONS_KEY=$(openssl rand -base64 32)" >> .env
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env

make demo
```

Open <http://localhost:5173>.

## Local development with uv

```bash
uv sync --all-extras --all-packages
make test                    # unit tests; Postgres tests skip without DATABASE_URL
uv run bondfoundry-finos mapping --format markdown

# These need Postgres at DATABASE_URL:
make migrate
make seed

# These need the full stack running and an ANTHROPIC_API_KEY:
make eval                    # 4-dim battery + AIGF coverage report
uv run bondfoundry-finos coverage --threshold 0.85
```

## Requirements

- Python 3.12 or newer (all packages).
- Docker and Docker Compose for the demo path.
- An `ANTHROPIC_API_KEY` for the agent to call Claude.

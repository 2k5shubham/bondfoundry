# Quick start

Two supported paths: a Docker compose demo and a local `uv`
development workflow.

## Docker compose (60-second demo)

```bash
cp .env.example .env
python -c "import secrets; print('BONDFOUNDRY_SESSION_SECRET=' + secrets.token_hex(32))" >> .env
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env

make demo
```

Open <http://localhost:5173>.

## Local development with uv

```bash
uv sync --all-extras --all-packages
make migrate
make seed
make test                    # 126+ unit tests across 5 packages
make eval                    # 4-dim battery + AIGF coverage report
bondfoundry-finos coverage --threshold 0.85
bondfoundry-finos mapping --format markdown
bondfoundry-finos evidence-pack --period 30d
```

## Requirements

- Python 3.12 or newer (all packages).
- Docker and Docker Compose for the demo path.
- An `ANTHROPIC_API_KEY` for the agent to call Claude.

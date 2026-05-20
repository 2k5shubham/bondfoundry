# Contributing to BondFoundry

Thank you for your interest in contributing to BondFoundry! This guide will help you get started with development.

## Prerequisites

- Python 3.11+
- Docker and Docker Compose
- [uv](https://github.com/astral-sh/uv) package manager
- Git

## Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/Skelf-Research/bondfoundry.git
   cd bondfoundry
   ```

2. **Install dependencies**
   ```bash
   uv sync --all-extras
   ```

3. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your preferred settings
   ```

4. **Install pre-commit hooks**
   ```bash
   uv run pre-commit install
   ```

5. **Start the development environment**
   ```bash
   docker compose up -d postgres redis
   ```

## Development Workflow

### Running the Application

```bash
# Start all services
docker compose up --build

# Or run API locally with external deps
docker compose up -d postgres redis
uv run uvicorn bondfoundry.main:app --reload
```

### Testing

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov

# Run specific test file
uv run pytest tests/test_specific.py
```

### Code Quality

```bash
# Lint code
uv run ruff check .

# Format code
uv run ruff format .

# Type checking
uv run mypy src/
```

### Database Migrations

```bash
# Create new migration
uv run alembic revision --autogenerate -m "description"

# Run migrations
uv run alembic upgrade head
```

## Project Structure

```
bondfoundry/
├── src/bondfoundry/           # Main application code
│   ├── api/                   # FastAPI routers and dependencies
│   │   └── routers/           # API endpoint modules
│   ├── domain/                # Domain entities (Pydantic models)
│   ├── engines/               # Pricing, risk, and cashflow engines
│   ├── integrations/          # External data adapters (curve providers)
│   ├── models/                # SQLAlchemy database models
│   ├── repositories/          # Data access layer
│   ├── schemas/               # API request/response schemas
│   ├── services/              # Business logic services
│   └── workers.py             # Dramatiq background tasks
├── tests/                     # Test suite
│   ├── unit/                  # Unit tests
│   ├── integration/           # Integration tests
│   └── api/                   # API tests
├── migrations/                # Alembic database migrations
├── examples/                  # Sample data and scripts
├── scripts/                   # CLI utilities
└── docs/                      # Documentation
    ├── adr/                   # Architecture Decision Records
    └── runbooks/              # Operational runbooks
```

## Milestone Guidelines

BondFoundry follows a milestone-based development approach. Each milestone must include:

1. **Implementation** - Working code that meets the milestone goals
2. **Tests** - Unit, integration, and API tests with good coverage
3. **Documentation** - Updated README, docs/, and inline documentation
4. **Quality** - Code passes linting, type checking, and formatting

### Current Milestones

- ✅ **Milestone 0**: Repository Foundation
- ✅ **Milestone 1**: Domain & Persistence Layer
- ✅ **Milestone 2**: Trade & Instrument APIs
- ✅ **Milestone 3**: Market Data & Curve Engine
- ✅ **Milestone 4**: Pricing & Risk Engine
- ✅ **Milestone 5**: End-of-Day & Scenario Workflows
- 🚧 **Milestone 6**: User Experience Layer (next)
- ⏳ **Milestone 7**: Production Hardening

See [docs/roadmap.md](docs/roadmap.md) for detailed milestone descriptions.

## Coding Standards

- **Type hints**: All functions must have type hints
- **Docstrings**: Public functions need docstrings
- **Error handling**: Use proper exception handling with meaningful messages
- **Testing**: New features require corresponding tests
- **Security**: Never commit secrets or sensitive data

## Pull Request Process

1. **Create feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make changes**
   - Follow coding standards
   - Add tests for new functionality
   - Update documentation as needed

3. **Test locally**
   ```bash
   uv run pytest
   uv run mypy src/
   uv run ruff check .
   ```

4. **Commit with conventional commits**
   ```bash
   git commit -m "feat: add trade ingestion endpoint"
   git commit -m "fix: handle missing instrument data"
   git commit -m "docs: update API documentation"
   ```

5. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

## Getting Help

- 📖 Check the [documentation](docs/)
- 🐛 [Create an issue](https://github.com/Skelf-Research/bondfoundry/issues) for bugs
- 💡 [Start a discussion](https://github.com/Skelf-Research/bondfoundry/discussions) for questions
- 📧 Contact the maintainers

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

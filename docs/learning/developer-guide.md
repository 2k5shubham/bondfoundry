# Developer Guide

A guide for developers who want to understand, extend, or contribute to BondFoundry.

## Table of Contents

1. [Development Setup](#development-setup)
2. [Code Organization](#code-organization)
3. [Adding New Features](#adding-new-features)
4. [Testing](#testing)
5. [Code Style](#code-style)
6. [Common Patterns](#common-patterns)
7. [Debugging](#debugging)

---

## Development Setup

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- uv (Python package manager)

### Initial Setup

```bash
# Clone the repository
git clone https://github.com/esploro-group/bondfoundry.git
cd bondfoundry

# Install dependencies
uv sync --all-extras

# Copy environment file
cp .env.example .env

# Start infrastructure (Postgres, Redis)
docker compose up -d postgres redis

# Run database migrations
uv run alembic upgrade head

# Start the API server
uv run uvicorn bondfoundry.main:app --reload
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=bondfoundry --cov-report=html

# Run specific test file
uv run pytest tests/unit/test_pricing.py

# Run specific test
uv run pytest tests/unit/test_pricing.py::TestBondPricingEngine::test_price_bond
```

### Code Quality

```bash
# Run linter
uv run ruff check src/

# Run type checker
uv run mypy src/

# Run formatter
uv run ruff format src/

# Run all checks (pre-commit)
uv run pre-commit run --all-files
```

---

## Code Organization

```
src/bondfoundry/
├── __init__.py
├── main.py              # FastAPI application entry point
├── config.py            # Configuration management
├── database.py          # Database connection setup
├── logging.py           # Structured logging
├── metrics.py           # Prometheus metrics
├── middleware.py        # HTTP middleware
├── workers.py           # Background task definitions
│
├── api/                 # API layer
│   ├── dependencies.py  # Dependency injection
│   └── routers/         # HTTP endpoints
│       ├── instruments.py
│       ├── trades.py
│       ├── positions.py
│       ├── curves.py
│       ├── pricing.py
│       └── reports.py
│
├── domain/              # Domain logic (pure Python)
│   ├── entities.py      # Value objects
│   └── protocols.py     # Interface definitions
│
├── engines/             # Calculation engines
│   ├── cashflow.py      # Cashflow generation
│   ├── pricing.py       # Bond pricing
│   └── risk.py          # Risk metrics
│
├── integrations/        # External integrations
│   └── curve_providers.py  # ECB, mock, CSV providers
│
├── models/              # SQLAlchemy ORM models
│   ├── base.py
│   ├── instrument.py
│   ├── trade.py
│   ├── position.py
│   ├── curve.py
│   ├── report.py
│   └── job.py
│
├── repositories/        # Data access layer
│   ├── base.py
│   ├── instrument.py
│   ├── trade.py
│   ├── position.py
│   ├── curve.py
│   ├── report.py
│   └── job.py
│
├── schemas/             # Pydantic schemas (API contracts)
│   ├── common.py
│   ├── instrument.py
│   ├── trade.py
│   ├── position.py
│   ├── curve.py
│   ├── pricing.py
│   └── report.py
│
└── services/            # Business logic orchestration
    ├── eod.py           # EOD workflow
    └── market_data.py   # Market data service
```

---

## Adding New Features

### Example: Adding a New Risk Metric (Spread Duration)

#### Step 1: Define the Domain Logic

```python
# src/bondfoundry/engines/risk.py

class BondRiskEngine:
    def calculate_spread_duration(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        spread_curve: YieldCurve,  # Credit spread curve
        as_of: date,
        position_size: Decimal = Decimal("1"),
    ) -> Decimal:
        """Calculate spread duration (CS01).

        Spread duration measures price sensitivity to credit spread changes.
        """
        # Get base price
        base_price = self.pricing_engine.price_bond(instrument, curve, as_of)

        # Shift spread curve by 1bp
        shifted_curve = self._shift_curve(spread_curve, Decimal("0.0001"))

        # Price with shifted spread
        shifted_price = self.pricing_engine.price_bond_with_spread(
            instrument, curve, shifted_curve, as_of
        )

        # Calculate CS01
        cs01 = (base_price.dirty_price - shifted_price.dirty_price) * position_size / 100

        return cs01
```

#### Step 2: Update the Schema

```python
# src/bondfoundry/schemas/pricing.py

class RiskResponse(BaseModel):
    """Response with risk metrics."""

    isin: str
    as_of: datetime.date
    dv01: Decimal
    duration: Decimal
    convexity: Optional[Decimal]
    spread_duration: Optional[Decimal] = Field(
        default=None,
        description="Credit spread duration (CS01)"
    )
    position_size: Decimal
```

#### Step 3: Update the API Endpoint

```python
# src/bondfoundry/api/routers/pricing.py

@router.post("/risk", response_model=RiskResponse)
async def calculate_risk(
    request: RiskRequest,
    repo: InstrumentRepositoryDep,
    curve_repo: CurveRepositoryDep,
):
    """Calculate risk metrics including spread duration."""
    instrument = await repo.get_by_isin(request.isin)
    curve = await curve_repo.get_latest_curve(instrument.currency, request.as_of)

    # Calculate base risk
    risk = risk_engine.calculate_risk_measures(
        instrument, curve, request.as_of, request.position_size
    )

    # Calculate spread duration if spread curve available
    spread_duration = None
    spread_curve = await curve_repo.get_spread_curve(instrument.currency, request.as_of)
    if spread_curve:
        spread_duration = risk_engine.calculate_spread_duration(
            instrument, curve, spread_curve, request.as_of, request.position_size
        )

    return RiskResponse(
        isin=instrument.isin,
        as_of=request.as_of,
        dv01=risk.dv01,
        duration=risk.duration,
        convexity=risk.convexity,
        spread_duration=spread_duration,
        position_size=request.position_size,
    )
```

#### Step 4: Add Tests

```python
# tests/unit/test_risk.py

class TestSpreadDuration:
    def test_spread_duration_calculation(self):
        """Test spread duration calculation."""
        instrument = create_test_instrument(coupon=Decimal("5.0"))
        base_curve = create_flat_curve(rate=Decimal("0.04"))
        spread_curve = create_flat_curve(rate=Decimal("0.01"))

        cs01 = risk_engine.calculate_spread_duration(
            instrument=instrument,
            curve=base_curve,
            spread_curve=spread_curve,
            as_of=date(2024, 1, 15),
            position_size=Decimal("1000000"),
        )

        # CS01 should be positive for long positions
        assert cs01 > 0
        # Should be proportional to duration
        assert cs01 < risk_engine.calculate_risk_measures(...).dv01 * 2
```

### Example: Adding a New Data Provider

#### Step 1: Implement the Protocol

```python
# src/bondfoundry/integrations/curve_providers.py

class BloombergCurveProvider:
    """Bloomberg curve data provider."""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.bloomberg.com/market-data"

    async def get_curve(self, date: date, currency: str) -> YieldCurve:
        """Fetch yield curve from Bloomberg."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/yield-curves/{currency}",
                params={"date": date.isoformat()},
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            response.raise_for_status()
            data = response.json()

        return self._parse_response(data, date, currency)

    def _parse_response(self, data: dict, date: date, currency: str) -> YieldCurve:
        """Parse Bloomberg API response into YieldCurve."""
        points = [
            CurvePoint(
                term=Decimal(str(p["tenor"])),
                rate=Decimal(str(p["yield"])) / 100,
                maturity_date=date + timedelta(days=int(p["tenor"] * 365)),
            )
            for p in data["points"]
        ]

        return YieldCurve(
            date=date,
            currency=currency,
            points=points,
            type="government",
        )
```

#### Step 2: Register the Provider

```python
# src/bondfoundry/services/market_data.py

class MarketDataService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.providers = {
            "ecb": ECBCurveProvider(),
            "mock": MockCurveProvider(),
            "bloomberg": BloombergCurveProvider(
                api_key=get_settings().bloomberg_api_key
            ),
        }

    async def ingest_curve(
        self,
        currency: str,
        date: date,
        source: str,
    ) -> CurveIngestionResult:
        provider = self.providers.get(source)
        if not provider:
            raise ValueError(f"Unknown provider: {source}")

        curve = await provider.get_curve(date, currency)
        # ... persist curve
```

---

## Testing

### Test Structure

```
tests/
├── conftest.py          # Shared fixtures
├── unit/                # Unit tests (isolated, fast)
│   ├── test_cashflow.py
│   ├── test_pricing.py
│   ├── test_risk.py
│   └── test_domain.py
├── integration/         # Integration tests (with DB)
│   ├── test_trade_flow.py
│   └── test_eod_workflow.py
└── api/                 # API tests (HTTP layer)
    ├── test_instruments.py
    └── test_pricing.py
```

### Writing Unit Tests

```python
# tests/unit/test_pricing.py

import pytest
from decimal import Decimal
from datetime import date

from bondfoundry.engines import BondPricingEngine, CashflowEngine
from bondfoundry.domain.entities import YieldCurve, CurvePoint


class TestBondPricingEngine:
    """Tests for bond pricing engine."""

    @pytest.fixture
    def cashflow_engine(self):
        """Create cashflow engine."""
        return CashflowEngine()

    @pytest.fixture
    def pricing_engine(self, cashflow_engine):
        """Create pricing engine."""
        return BondPricingEngine(cashflow_engine)

    @pytest.fixture
    def flat_curve(self):
        """Create a flat yield curve at 5%."""
        return YieldCurve(
            date=date(2024, 1, 15),
            currency="USD",
            points=[
                CurvePoint(term=Decimal("1"), rate=Decimal("0.05"), maturity_date=date(2025, 1, 15)),
                CurvePoint(term=Decimal("5"), rate=Decimal("0.05"), maturity_date=date(2029, 1, 15)),
                CurvePoint(term=Decimal("10"), rate=Decimal("0.05"), maturity_date=date(2034, 1, 15)),
            ],
            type="government",
        )

    def test_price_bond_at_par(self, pricing_engine, flat_curve):
        """When coupon rate equals yield, bond prices at par."""
        # Arrange
        instrument = create_instrument(coupon=Decimal("5.0"))
        as_of = date(2024, 1, 15)

        # Act
        result = pricing_engine.price_bond(instrument, flat_curve, as_of)

        # Assert
        assert result.clean_price == pytest.approx(100, rel=0.01)

    def test_price_bond_above_par_when_coupon_higher(self, pricing_engine, flat_curve):
        """When coupon > yield, bond prices above par."""
        instrument = create_instrument(coupon=Decimal("6.0"))
        result = pricing_engine.price_bond(instrument, flat_curve, date(2024, 1, 15))

        assert result.clean_price > 100

    def test_price_bond_below_par_when_coupon_lower(self, pricing_engine, flat_curve):
        """When coupon < yield, bond prices below par."""
        instrument = create_instrument(coupon=Decimal("4.0"))
        result = pricing_engine.price_bond(instrument, flat_curve, date(2024, 1, 15))

        assert result.clean_price < 100
```

### Writing Integration Tests

```python
# tests/integration/test_eod_workflow.py

import pytest
from datetime import date
from decimal import Decimal

from bondfoundry.services import EODWorkflowService


@pytest.mark.asyncio
class TestEODWorkflow:
    """Integration tests for EOD workflow."""

    async def test_eod_valuation_complete_flow(self, db_session, seed_data):
        """Test complete EOD valuation flow."""
        # Arrange
        service = EODWorkflowService(db_session)
        portfolio_id = "TEST_PORTFOLIO"
        as_of = date(2024, 1, 15)

        # Act
        result = await service.run_eod_valuation(
            portfolio_id=portfolio_id,
            as_of=as_of,
        )

        # Assert
        assert result.status == "completed"
        assert result.position_count > 0
        assert result.failed == 0
        assert result.total_market_value > 0
        assert result.total_dv01 > 0

    async def test_eod_handles_missing_curve(self, db_session):
        """Test EOD handles missing curve gracefully."""
        service = EODWorkflowService(db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="No curve found"):
            await service.run_eod_valuation(
                portfolio_id="TEST",
                as_of=date(2099, 1, 1),  # Future date, no curve
            )
```

### Test Fixtures

```python
# tests/conftest.py

import pytest
from datetime import date
from decimal import Decimal

from bondfoundry.models import Instrument
from bondfoundry.models.instrument import CouponFrequency, DayCountConvention


@pytest.fixture
def sample_instrument():
    """Create a sample instrument for testing."""
    return Instrument(
        isin="TEST12345678",
        issuer="Test Issuer",
        currency="USD",
        coupon=Decimal("2.5"),
        frequency=CouponFrequency.SEMIANNUAL,
        day_count=DayCountConvention.ACT_ACT,
        issue_date=date(2022, 1, 15),
        maturity_date=date(2027, 1, 15),
        face_value=Decimal("100"),
    )


def create_instrument(**kwargs) -> Instrument:
    """Factory function for test instruments."""
    defaults = {
        "isin": "TEST12345678",
        "issuer": "Test Issuer",
        "currency": "USD",
        "coupon": Decimal("2.5"),
        "frequency": CouponFrequency.SEMIANNUAL,
        "day_count": DayCountConvention.ACT_ACT,
        "issue_date": date(2022, 1, 15),
        "maturity_date": date(2027, 1, 15),
        "face_value": Decimal("100"),
    }
    defaults.update(kwargs)
    return Instrument(**defaults)
```

---

## Code Style

### Python Style Guide

We follow PEP 8 with these additions:

```python
# Good: Descriptive names
def calculate_modified_duration(instrument, curve, as_of):
    ...

# Bad: Abbreviated names
def calc_mod_dur(inst, crv, dt):
    ...

# Good: Type hints
def get_rate(self, term: Decimal) -> Decimal:
    ...

# Good: Docstrings for public methods
def price_bond(self, instrument: Instrument, curve: YieldCurve, as_of: date) -> PricingResult:
    """Calculate bond price using discounted cashflow methodology.

    Args:
        instrument: Bond instrument to price
        curve: Yield curve for discounting
        as_of: Valuation date

    Returns:
        PricingResult with clean price, dirty price, and accrued interest

    Raises:
        ValueError: If instrument has no future cashflows
    """
    ...
```

### Import Organization

```python
# Standard library
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

# Third-party
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

# Local application
from bondfoundry.domain.entities import YieldCurve
from bondfoundry.engines import BondPricingEngine
from bondfoundry.models import Instrument
```

---

## Common Patterns

### Repository Pattern

```python
class InstrumentRepository:
    """Data access for instruments."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_isin(self, isin: str) -> Optional[Instrument]:
        result = await self.session.execute(
            select(Instrument).where(Instrument.isin == isin)
        )
        return result.scalar_one_or_none()

    async def create(self, data: InstrumentCreate) -> Instrument:
        instrument = Instrument(**data.model_dump())
        self.session.add(instrument)
        await self.session.flush()
        return instrument

    async def list(self, limit: int = 100, offset: int = 0) -> List[Instrument]:
        result = await self.session.execute(
            select(Instrument).limit(limit).offset(offset)
        )
        return list(result.scalars().all())
```

### Service Layer Pattern

```python
class EODWorkflowService:
    """Orchestrates EOD valuation workflow."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.position_repo = PositionRepository(session)
        self.instrument_repo = InstrumentRepository(session)
        self.curve_repo = CurveRepository(session)
        self.report_repo = ReportRepository(session)
        self.pricing_engine = BondPricingEngine(CashflowEngine())
        self.risk_engine = BondRiskEngine(self.pricing_engine, CashflowEngine())

    async def run_eod_valuation(self, portfolio_id: str, as_of: date) -> EODResult:
        """Run end-of-day valuation for a portfolio."""
        # 1. Get positions
        positions = await self.position_repo.get_positions(portfolio_id, as_of)

        # 2. Price each position
        results = []
        for position in positions:
            instrument = await self.instrument_repo.get_by_isin(position.isin)
            curve = await self.curve_repo.get_latest_curve(instrument.currency, as_of)

            pricing = self.pricing_engine.price_bond(instrument, curve, as_of)
            risk = self.risk_engine.calculate_risk_measures(
                instrument, curve, as_of, position.quantity
            )

            results.append(ValuationItem(position, pricing, risk))

        # 3. Create report
        report = await self.report_repo.create_eod_report(portfolio_id, as_of, results)

        return EODResult(report_id=report.id, ...)
```

### Dependency Injection

```python
# dependencies.py
AsyncSessionDep = Annotated[AsyncSession, Depends(get_db_session)]

def get_pricing_engine() -> BondPricingEngine:
    return BondPricingEngine(CashflowEngine())

PricingEngineDep = Annotated[BondPricingEngine, Depends(get_pricing_engine)]

# router.py
@router.post("/price")
async def price_bond(
    request: PricingRequest,
    session: AsyncSessionDep,
    pricing_engine: PricingEngineDep,
):
    repo = InstrumentRepository(session)
    instrument = await repo.get_by_isin(request.isin)
    ...
```

---

## Debugging

### Enable Debug Logging

```bash
# Set environment variable
export LOG_LEVEL=DEBUG

# Or in .env
LOG_LEVEL=DEBUG
```

### SQL Query Logging

```python
# In development, enable SQL echo
# database.py
engine = create_async_engine(
    settings.database_url,
    echo=True,  # Log all SQL queries
)
```

### Using pdb

```python
# Add breakpoint in code
import pdb; pdb.set_trace()

# Or use Python 3.7+ breakpoint()
breakpoint()
```

### VS Code Debug Configuration

```json
// .vscode/launch.json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": ["bondfoundry.main:app", "--reload"],
      "jinja": true,
      "justMyCode": false
    },
    {
      "name": "Pytest",
      "type": "python",
      "request": "launch",
      "module": "pytest",
      "args": ["-v", "${file}"],
      "jinja": true
    }
  ]
}
```

---

## Security

### Authentication

BondFoundry uses API key authentication in production:

```python
# Testing with authentication
from fastapi.testclient import TestClient

client = TestClient(app)
response = client.get(
    "/api/v1/instruments/",
    headers={"X-API-Key": "test-api-key"}
)
```

### Security Headers

The `SecurityHeadersMiddleware` automatically adds security headers:

```python
# middleware.py
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response
```

### Input Validation

Always validate user input:

```python
# Good: Validate file uploads
@router.post("/upload-csv")
async def upload_csv(file: UploadFile):
    # Check file size
    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(413, "File too large")

    # Validate content type
    if not file.content_type == "text/csv":
        raise HTTPException(400, "Invalid file type")

    # Parse with row limit
    reader = csv.DictReader(io.StringIO(content.decode()))
    rows = list(itertools.islice(reader, settings.max_csv_rows + 1))
    if len(rows) > settings.max_csv_rows:
        raise HTTPException(400, f"Too many rows (max: {settings.max_csv_rows})")
```

### Production Configuration

Always validate production settings:

```python
# config.py
@model_validator(mode="after")
def validate_production_settings(self) -> "Settings":
    if self.is_production:
        if self.secret_key == "dev-secret-key-change-in-production":
            raise ValueError("SECRET_KEY must be changed in production")
        if self.cors_origins == "*":
            raise ValueError("CORS_ORIGINS cannot be '*' in production")
        if not self.auth_enabled:
            raise ValueError("AUTH_ENABLED must be true in production")
    return self
```

### Error Handling

Return generic errors in production:

```python
# Good: Generic error in production
@router.post("/trades/")
async def create_trade(trade: TradeCreate):
    try:
        return await service.create_trade(trade)
    except Exception as e:
        if settings.is_production:
            raise HTTPException(500, "An error occurred")
        else:
            raise HTTPException(500, str(e))
```

---

## Contributing

### Pull Request Process

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make changes with tests
4. Run all checks: `uv run pre-commit run --all-files`
5. Commit with descriptive message
6. Push and create PR

### Commit Message Format

```
type(scope): short description

Longer description if needed.

Fixes #123
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

### Code Review Checklist

- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] Type hints included
- [ ] No security issues
- [ ] Follows existing patterns

---

## Next Steps

- [Architecture Overview](./architecture-overview.md) - System design
- [Domain Concepts](./domain-concepts.md) - Fixed income terminology
- [API Tutorial](./api-tutorial.md) - Hands-on examples

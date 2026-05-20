# Architecture Overview

This document explains BondFoundry's architecture, design decisions, and how components interact.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              BondFoundry                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│  │   Clients    │    │   Clients    │    │   Clients    │                  │
│  │  (REST API)  │    │    (CLI)     │    │  (Dashboard) │                  │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘                  │
│         │                   │                   │                           │
│         └───────────────────┼───────────────────┘                           │
│                             │                                               │
│                             ▼                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                        FastAPI Application                            │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐     │  │
│  │  │ Instruments│  │   Trades   │  │   Curves   │  │  Pricing   │     │  │
│  │  │   Router   │  │   Router   │  │   Router   │  │   Router   │     │  │
│  │  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘     │  │
│  │        │               │               │               │             │  │
│  │        └───────────────┴───────────────┴───────────────┘             │  │
│  │                                │                                      │  │
│  │  ┌─────────────────────────────┼─────────────────────────────────┐   │  │
│  │  │                    Service Layer                               │   │  │
│  │  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │   │  │
│  │  │  │  EODWorkflow │  │  MarketData  │  │   Pricing    │        │   │  │
│  │  │  │   Service    │  │   Service    │  │   Engines    │        │   │  │
│  │  │  └──────────────┘  └──────────────┘  └──────────────┘        │   │  │
│  │  └────────────────────────────────────────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                             │                                               │
│         ┌───────────────────┼───────────────────┐                          │
│         │                   │                   │                          │
│         ▼                   ▼                   ▼                          │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                 │
│  │  PostgreSQL  │    │    Redis     │    │   Workers    │                 │
│  │  (Persistence│    │   (Cache/    │    │  (Dramatiq)  │                 │
│  │   & History) │    │    Queue)    │    │              │                 │
│  └──────────────┘    └──────────────┘    └──────────────┘                 │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

## Layer Responsibilities

### 1. API Layer (`src/bondfoundry/api/`)

The API layer handles HTTP requests and responses using FastAPI.

```
api/
├── routers/           # Endpoint definitions
│   ├── instruments.py # Bond instrument CRUD
│   ├── trades.py      # Trade ingestion
│   ├── positions.py   # Position queries
│   ├── curves.py      # Yield curve management
│   ├── pricing.py     # Pricing calculations
│   └── reports.py     # EOD and scenario reports
└── dependencies.py    # Dependency injection
```

**Key Concepts:**
- Each router handles a specific domain entity
- Dependencies provide database sessions and repositories
- Pydantic schemas validate all input/output

**Example Flow:**
```python
# Request: POST /api/v1/pricing/price
# 1. FastAPI validates request body against PricingRequest schema
# 2. Dependency injection provides database session
# 3. Router calls pricing engine
# 4. Response serialized to PricingResponse schema
```

### 2. Service Layer (`src/bondfoundry/services/`)

Services orchestrate complex business logic across multiple components.

```
services/
├── eod.py           # End-of-day valuation workflow
└── market_data.py   # Market data fetching and caching
```

**EODWorkflowService Example:**
```python
class EODWorkflowService:
    """Orchestrates end-of-day valuation."""

    async def run_eod_valuation(self, portfolio_id, as_of):
        # 1. Fetch positions for portfolio
        positions = await self.position_repo.get_positions(portfolio_id, as_of)

        # 2. Get yield curve for pricing
        curve = await self.curve_repo.get_latest_curve(currency, as_of)

        # 3. Price each position
        for position in positions:
            instrument = await self.instrument_repo.get_by_isin(position.isin)
            pricing = self.pricing_engine.price_bond(instrument, curve, as_of)
            risk = self.risk_engine.calculate_risk(instrument, curve, as_of)

        # 4. Persist report
        report = await self.report_repo.create_report(...)
        return report
```

### 3. Domain Layer (`src/bondfoundry/domain/`)

Pure domain logic with no external dependencies.

```
domain/
├── entities.py    # Value objects (CurvePoint, ScenarioShift, etc.)
└── protocols.py   # Interface definitions (CurveProvider, etc.)
```

**Why Protocols?**
Protocols define contracts that implementations must follow:

```python
class CurveProvider(Protocol):
    """Interface for yield curve data providers."""

    async def get_curve(self, date: date, currency: str) -> YieldCurve:
        """Fetch yield curve for date and currency."""
        ...
```

This allows swapping implementations (ECB, mock, CSV) without changing business logic.

### 4. Engine Layer (`src/bondfoundry/engines/`)

Core calculation engines for pricing and risk.

```
engines/
├── cashflow.py    # Cashflow generation
├── pricing.py     # Bond pricing
└── risk.py        # Risk metrics (DV01, duration)
```

**Cashflow Engine:**
```python
class CashflowEngine:
    def generate_cashflows(self, instrument, as_of):
        """Generate future cashflows for a bond."""
        cashflows = []

        # Calculate coupon dates
        coupon_dates = self._generate_coupon_schedule(
            instrument.issue_date,
            instrument.maturity_date,
            instrument.frequency
        )

        # Create coupon cashflows
        for date in coupon_dates:
            if date > as_of:
                amount = instrument.face_value * (instrument.coupon / 100) / frequency
                cashflows.append(Cashflow(date, amount))

        # Add principal at maturity
        cashflows.append(Cashflow(instrument.maturity_date, instrument.face_value))

        return cashflows
```

**Pricing Engine:**
```python
class BondPricingEngine:
    def price_bond(self, instrument, curve, as_of):
        """Calculate bond price using discounted cashflows."""
        cashflows = self.cashflow_engine.generate_cashflows(instrument, as_of)

        dirty_price = Decimal("0")
        for cf in cashflows:
            # Get discount rate from curve
            term = (cf.date - as_of).days / 365
            rate = curve.get_rate(term)

            # Discount cashflow
            discount_factor = 1 / (1 + rate) ** term
            dirty_price += cf.amount * discount_factor

        # Calculate accrued interest
        accrued = self._calculate_accrued(instrument, as_of)
        clean_price = dirty_price - accrued

        return PricingResult(clean_price, dirty_price, accrued)
```

### 5. Repository Layer (`src/bondfoundry/repositories/`)

Data access abstraction using SQLAlchemy.

```
repositories/
├── base.py          # Base repository class
├── instrument.py    # Instrument queries
├── trade.py         # Trade queries
├── position.py      # Position queries
├── curve.py         # Curve queries
├── report.py        # Report queries
└── job.py           # Background job queries
```

**Repository Pattern Benefits:**
1. Decouples business logic from database
2. Makes testing easier (mock repositories)
3. Centralizes query logic

```python
class InstrumentRepository:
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
```

### 6. Model Layer (`src/bondfoundry/models/`)

SQLAlchemy ORM models defining database schema.

```
models/
├── base.py        # Base model with common fields
├── instrument.py  # Instrument model
├── trade.py       # Trade model
├── position.py    # Position model
├── curve.py       # Curve and CurvePoint models
├── report.py      # Report and ReportItem models
└── job.py         # Background job model
```

**Model Relationships:**
```python
class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True)
    portfolio_id = Column(String(50), nullable=False, index=True)
    isin = Column(String(12), ForeignKey("instruments.isin"), nullable=False)

    # Relationships
    instrument = relationship("Instrument", back_populates="trades")

class Position(Base):
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True)
    portfolio_id = Column(String(50), nullable=False)
    isin = Column(String(12), ForeignKey("instruments.isin"), nullable=False)
    as_of = Column(Date, nullable=False)
    quantity = Column(Numeric(18, 4), nullable=False)

    # Composite index for efficient queries
    __table_args__ = (
        Index("ix_positions_portfolio_date", "portfolio_id", "as_of"),
    )
```

## Data Flow Examples

### Example 1: Trade Booking

```
Client                API              Service           Repository         Database
  │                    │                  │                  │                 │
  │ POST /trades/      │                  │                  │                 │
  │ ─────────────────► │                  │                  │                 │
  │                    │                  │                  │                 │
  │                    │ validate schema  │                  │                 │
  │                    │ ◄──────────────► │                  │                 │
  │                    │                  │                  │                 │
  │                    │ trade_repo.create()                 │                 │
  │                    │ ──────────────────────────────────► │                 │
  │                    │                  │                  │ INSERT trade    │
  │                    │                  │                  │ ───────────────►│
  │                    │                  │                  │                 │
  │                    │ position_repo.update()              │                 │
  │                    │ ──────────────────────────────────► │                 │
  │                    │                  │                  │ UPDATE position │
  │                    │                  │                  │ ───────────────►│
  │                    │                  │                  │                 │
  │ 201 TradeResponse  │                  │                  │                 │
  │ ◄───────────────── │                  │                  │                 │
```

### Example 2: Bond Pricing

```
Client                API           PricingEngine      CashflowEngine       Curve
  │                    │                  │                  │                 │
  │ POST /pricing/price│                  │                  │                 │
  │ ─────────────────► │                  │                  │                 │
  │                    │                  │                  │                 │
  │                    │ price_bond()     │                  │                 │
  │                    │ ───────────────► │                  │                 │
  │                    │                  │                  │                 │
  │                    │                  │ generate_cashflows()               │
  │                    │                  │ ───────────────► │                 │
  │                    │                  │ ◄─── cashflows ─ │                 │
  │                    │                  │                  │                 │
  │                    │                  │ for each cashflow:                 │
  │                    │                  │                  │                 │
  │                    │                  │ get_rate(term)   │                 │
  │                    │                  │ ────────────────────────────────► │
  │                    │                  │ ◄────── rate ───────────────────── │
  │                    │                  │                  │                 │
  │                    │                  │ discount & sum   │                 │
  │                    │ ◄─ PricingResult │                  │                 │
  │                    │                  │                  │                 │
  │ PricingResponse    │                  │                  │                 │
  │ ◄───────────────── │                  │                  │                 │
```

## Configuration

### Environment Variables

Configuration flows through `src/bondfoundry/config.py`:

```python
class Settings(BaseSettings):
    # Database
    database_url: str
    database_pool_size: int = 5

    # Redis
    redis_url: str

    # Security
    auth_enabled: bool = False
    api_keys: Optional[str] = None

    # Observability
    log_level: str = "INFO"
    metrics_enabled: bool = True
```

### Dependency Injection

FastAPI's dependency injection wires components together:

```python
# dependencies.py
AsyncSessionDep = Annotated[AsyncSession, Depends(get_db_session)]

def get_instrument_repository(session: AsyncSessionDep) -> InstrumentRepository:
    return InstrumentRepository(session)

InstrumentRepositoryDep = Annotated[
    InstrumentRepository,
    Depends(get_instrument_repository)
]

# router.py
@router.get("/{isin}")
async def get_instrument(isin: str, repo: InstrumentRepositoryDep):
    return await repo.get_by_isin(isin)
```

## Background Processing

### Dramatiq Workers

Long-running tasks execute asynchronously:

```python
# workers.py
import dramatiq

@dramatiq.actor
def run_eod_valuation_task(portfolio_id: str, as_of: str):
    """Background task for EOD valuation."""
    async def _run():
        async with get_db_session() as session:
            service = EODWorkflowService(session)
            await service.run_eod_valuation(portfolio_id, date.fromisoformat(as_of))

    asyncio.run(_run())
```

**Task Queue Flow:**
```
API Request           Redis Queue              Worker
     │                    │                      │
     │ enqueue task       │                      │
     │ ─────────────────► │                      │
     │                    │                      │
     │ return task_id     │                      │
     │ ◄───────────────── │                      │
     │                    │                      │
     │                    │  poll for tasks      │
     │                    │ ◄──────────────────  │
     │                    │                      │
     │                    │  task message        │
     │                    │ ───────────────────► │
     │                    │                      │
     │                    │          execute run_eod_valuation_task
     │                    │                      │
     │                    │  ack completion      │
     │                    │ ◄──────────────────  │
```

## Error Handling

### Structured Error Responses

All errors return consistent JSON:

```python
class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None
    timestamp: str

# Usage in router
@router.get("/{isin}")
async def get_instrument(isin: str, repo: InstrumentRepositoryDep):
    instrument = await repo.get_by_isin(isin)
    if not instrument:
        raise HTTPException(
            status_code=404,
            detail=f"Instrument {isin} not found"
        )
    return instrument
```

### Correlation IDs

Every request gets a correlation ID for tracing:

```python
# Middleware adds correlation ID
class CorrelationIdMiddleware:
    async def dispatch(self, request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid4())
        set_correlation_id(correlation_id)

        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response

# Logs include correlation ID
{"timestamp": "2024-01-15T10:00:00Z", "correlation_id": "abc-123", "message": "..."}
```

## Testing Strategy

### Test Pyramid

```
         ┌─────────┐
         │   E2E   │  ← Few, slow, test full flows
         ├─────────┤
         │ Integr. │  ← API tests with test DB
         ├─────────┤
         │  Unit   │  ← Many, fast, isolated
         └─────────┘
```

### Unit Test Example

```python
# tests/unit/test_pricing.py
class TestBondPricingEngine:
    def test_price_bond_at_par(self):
        """Bond trading at par when coupon equals yield."""
        instrument = create_test_instrument(coupon=Decimal("5.0"))
        curve = create_flat_curve(rate=Decimal("0.05"))

        result = pricing_engine.price_bond(instrument, curve, as_of)

        assert result.clean_price == pytest.approx(100, rel=0.01)
```

## Security Considerations

1. **API Authentication**: Optional API key validation via middleware
2. **Rate Limiting**: Configurable requests-per-minute limits
3. **Input Validation**: Pydantic schemas validate all inputs
4. **SQL Injection**: SQLAlchemy ORM prevents injection
5. **CORS**: Configurable allowed origins

## Performance Considerations

1. **Database Connection Pooling**: SQLAlchemy async pool
2. **Caching**: Redis for curve data and frequently accessed entities
3. **Batch Operations**: Bulk endpoints for instruments and trades
4. **Async I/O**: All database operations are async
5. **Background Tasks**: Heavy calculations run in workers

## Next Steps

- [Domain Concepts](./domain-concepts.md) - Understand fixed income terminology
- [API Tutorial](./api-tutorial.md) - Learn to use the API
- [Developer Guide](./developer-guide.md) - Extend the platform

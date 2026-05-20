# ADR 001: Domain Modeling Decisions

**Status:** Accepted  
**Date:** 2024-12-16  
**Deciders:** Development Team  

## Context

BondFoundry requires a domain model that accurately represents fixed-income securities, trades, positions, market data, and risk calculations while being practical for implementation and performant for buy-side post-trade workflows.

## Decision

We have adopted the following domain modeling approach:

### 1. Entity Design Principles

- **Immutable Value Objects**: Domain entities like `Cashflow`, `PricingResult`, `RiskMeasures` are immutable using Pydantic's frozen=True
- **Rich Domain Models**: Models contain business logic and validation beyond simple data containers
- **Clear Separation**: Database models (SQLAlchemy) are separate from domain entities (Pydantic) to allow independent evolution

### 2. Instrument Modeling

```python
class Instrument(Base):
    isin: str  # Primary identifier (ISIN-12)
    issuer: str
    currency: str (ISO 3-letter)
    coupon: Decimal  # Annual rate as decimal
    frequency: CouponFrequency  # ANNUAL, SEMIANNUAL, etc.
    day_count: DayCountConvention  # ACT/ACT, 30E/360, etc.
    issue_date: date
    maturity_date: date
    face_value: Decimal  # Default 100
```

**Rationale**: 
- ISIN as primary key aligns with industry standards
- Decimal for financial amounts avoids floating-point precision issues
- Enums for frequency/day-count ensure data consistency
- Covers vanilla fixed-rate bonds initially, extensible for other types

### 3. Trade and Position Modeling

```python
class Trade(Base):
    portfolio_id: str
    isin: str  # FK to Instrument
    trade_date: date
    settle_date: date
    side: TradeSide  # BUY/SELL
    quantity: Decimal  # Always positive, side determines direction
    price: Decimal  # Clean price
    
    @property
    def signed_quantity(self) -> Decimal:
        # Business logic in model
```

```python
class Position(Base):
    portfolio_id: str
    isin: str
    as_of: date
    quantity: Decimal  # Net position (can be negative)
    cost_basis: Optional[Decimal]
```

**Rationale**:
- Separate trade and position concepts for audit trail vs. current state
- Signed quantity property encapsulates buy/sell logic
- Position uniqueness enforced at portfolio/ISIN/date level
- Supports multiple portfolios in single database

### 4. Yield Curve Modeling

```python
class Curve(Base):
    date: date
    currency: str
    type: CurveType  # PAR, ZERO, SPOT, FORWARD
    source: CurveSource  # ECB, UST, STATIC_CSV, MOCK

class CurvePoint(Base):
    curve_id: int  # FK
    term: Decimal  # Years (e.g., 1.5 for 18 months)
    maturity_date: date
    rate: Decimal  # As decimal (0.05 for 5%)
```

**Rationale**:
- Header/detail pattern allows efficient storage and querying
- Multiple curve types and sources for different use cases
- Term in years enables fractional periods and easy interpolation
- Rates as decimals (not basis points) for direct calculation use

### 5. Reporting and Jobs

```python
class Report(Base):
    portfolio_id: str
    as_of: date
    type: ReportType  # EOD, SCENARIO, INTRADAY
    status: ReportStatus
    payload: Optional[Dict[str, Any]]  # JSON for summary data

class ReportItem(Base):
    report_id: int
    isin: str
    # Per-instrument metrics
```

**Rationale**:
- Separate header/items for efficient storage of large reports
- JSON payload for flexible summary data without schema changes
- Status tracking enables async processing monitoring
- Audit trail through immutable report history

### 6. Repository Pattern

- **Generic Base Repository**: Common CRUD operations with type safety
- **Specialized Repositories**: Domain-specific queries (e.g., `get_latest_curve`)
- **Async/Await**: All database operations are async for scalability
- **Session Management**: Repository receives session, doesn't manage it

### 7. Domain Protocols

```python
class CurveProvider(Protocol):
    async def get_curve(date: date, currency: str) -> Optional[YieldCurve]

class PricingEngine(Protocol):
    def price_bond(instrument, curve, as_of) -> PricingResult
```

**Rationale**:
- Protocols (interfaces) enable dependency injection and testing
- Separate adapters for different curve providers (ECB, Treasury, etc.)
- Pricing engines can be swapped based on instrument type or requirements

## Consequences

### Positive

- **Type Safety**: Pydantic + mypy catches type errors at development time
- **Testability**: Clear interfaces enable easy mocking and unit testing  
- **Extensibility**: Protocol-based design allows new implementations
- **Performance**: Async repositories scale with connection pooling
- **Data Integrity**: Constraints and validation prevent invalid states

### Negative

- **Complexity**: Separation of domain/persistence adds abstraction layers
- **Learning Curve**: Developers must understand async/await and repository patterns
- **Migration Overhead**: Schema changes require coordinated model/migration updates

### Risks and Mitigations

- **Risk**: Over-engineering for current scope
  - **Mitigation**: Start with simple implementations, evolve based on actual needs

- **Risk**: Performance overhead from abstraction layers  
  - **Mitigation**: Profile and optimize specific bottlenecks, use raw SQL for complex queries if needed

- **Risk**: Async complexity in business logic
  - **Mitigation**: Keep domain entities synchronous, async only at repository boundary

## Alternatives Considered

1. **Active Record Pattern**: Rejected due to tight coupling between domain and persistence
2. **Single Entity Model**: Rejected due to reduced flexibility for different use cases
3. **NoSQL Document Store**: Rejected due to relational nature of financial data and ACID requirements
4. **Synchronous Repository**: Rejected due to scalability requirements

## Implementation Notes

- Use SQLAlchemy 2.0+ with async engine
- Pydantic v2 for domain models with validation
- Decimal type for all financial amounts
- UTC timestamps for all datetime fields
- Foreign keys with appropriate indexes for query performance

## References

- [Domain-Driven Design by Eric Evans](https://domainlanguage.com/ddd/)
- [Repository Pattern](https://martinfowler.com/eaaCatalog/repository.html)
- [ISDA Master Agreement](https://www.isda.org/) (for trade conventions)
- [Bloomberg Data Dictionary](https://www.bloomberg.com/professional/support/documentation/) (for instrument fields)

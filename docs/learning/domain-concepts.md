# Fixed Income Domain Concepts

This guide explains the core concepts of fixed income investing and how they're implemented in BondFoundry.

## Table of Contents

1. [What is a Bond?](#what-is-a-bond)
2. [Bond Characteristics](#bond-characteristics)
3. [Yield Curves](#yield-curves)
4. [Bond Pricing](#bond-pricing)
5. [Risk Metrics](#risk-metrics)
6. [Day Count Conventions](#day-count-conventions)
7. [Scenarios and Stress Testing](#scenarios-and-stress-testing)

---

## What is a Bond?

A **bond** is a debt instrument where an investor loans money to an entity (government or corporation) for a defined period at a fixed or variable interest rate.

### Bond Lifecycle

```
Issue Date           Coupon Payments                    Maturity
    │                    │   │   │   │                      │
    ▼                    ▼   ▼   ▼   ▼                      ▼
────┼────────────────────┼───┼───┼───┼──────────────────────┼────►
    │                    │   │   │   │                      │
    │                    $25 $25 $25 $25                    │
    │                                                       │
    └── Investor pays $1000 (face value)                   │
                                                           │
                        Investor receives $1000 + final coupon ─┘
```

### Example: US Treasury Bond

```
Face Value:     $1,000
Coupon Rate:    2.5% annually
Frequency:      Semi-annual (pays every 6 months)
Issue Date:     January 15, 2022
Maturity:       January 15, 2027

Cashflows:
- Every 6 months: $1,000 × 2.5% ÷ 2 = $12.50
- At maturity: $12.50 + $1,000 = $1,012.50
```

### BondFoundry Implementation

```python
# Creating a bond instrument
instrument = Instrument(
    isin="US912828XG55",
    issuer="US Treasury",
    currency="USD",
    coupon=Decimal("2.5"),      # 2.5% annual coupon
    frequency=CouponFrequency.SEMIANNUAL,
    day_count=DayCountConvention.ACT_ACT,
    issue_date=date(2022, 1, 15),
    maturity_date=date(2027, 1, 15),
    face_value=Decimal("1000"),
)
```

---

## Bond Characteristics

### 1. ISIN (International Securities Identification Number)

A 12-character alphanumeric code that uniquely identifies a security.

```
US 912828XG5 5
│  │         │
│  │         └── Check digit
│  └── National security identifier
└── Country code
```

### 2. Coupon Rate

The annual interest rate paid on the bond's face value.

| Coupon Type | Description | Example |
|-------------|-------------|---------|
| Fixed | Same rate throughout life | 2.5% annually |
| Zero | No coupons (sold at discount) | Treasury Bills |
| Floating | Rate adjusts periodically | LIBOR + 50bp |

### 3. Coupon Frequency

How often coupon payments are made:

```python
class CouponFrequency(Enum):
    ANNUAL = "annual"           # Once per year
    SEMIANNUAL = "semiannual"   # Twice per year (most common for US)
    QUARTERLY = "quarterly"     # Four times per year
    MONTHLY = "monthly"         # Twelve times per year
```

### 4. Maturity

When the bond's principal is repaid:

| Term | Typical Use |
|------|-------------|
| Short-term | < 1 year (T-Bills, Commercial Paper) |
| Medium-term | 1-10 years (Notes) |
| Long-term | > 10 years (Bonds) |

---

## Yield Curves

A **yield curve** shows the relationship between interest rates and time to maturity.

### Curve Shapes

```
Rate                          Rate                          Rate
 │    ╱─────────────           │                              │     ╲
 │   ╱                         │  ───────────────             │      ╲─────
 │  ╱                          │                              │
 │ ╱                           │                              │
 └────────────────►           └────────────────►            └────────────────►
       Term                         Term                          Term

   Normal (Upward)               Flat                        Inverted
   (Economic growth)         (Uncertainty)              (Recession signal)
```

### Yield Curve Points

A curve is defined by rates at various terms (tenors):

| Tenor | Rate | Description |
|-------|------|-------------|
| 3M | 5.20% | 3-month rate |
| 6M | 5.10% | 6-month rate |
| 1Y | 4.80% | 1-year rate |
| 2Y | 4.50% | 2-year rate |
| 5Y | 4.30% | 5-year rate |
| 10Y | 4.45% | 10-year rate |
| 30Y | 4.60% | 30-year rate |

### BondFoundry Implementation

```python
# Creating a yield curve
curve = YieldCurve(
    date=date(2024, 1, 15),
    currency="USD",
    type="government",
    points=[
        CurvePoint(term=Decimal("0.25"), rate=Decimal("0.0520"), maturity_date=date(2024, 4, 15)),
        CurvePoint(term=Decimal("1"), rate=Decimal("0.0480"), maturity_date=date(2025, 1, 15)),
        CurvePoint(term=Decimal("2"), rate=Decimal("0.0450"), maturity_date=date(2026, 1, 15)),
        CurvePoint(term=Decimal("5"), rate=Decimal("0.0430"), maturity_date=date(2029, 1, 15)),
        CurvePoint(term=Decimal("10"), rate=Decimal("0.0445"), maturity_date=date(2034, 1, 15)),
    ]
)

# Interpolating rates for any term
rate_at_3y = curve.get_rate(Decimal("3"))  # Linear interpolation
```

### Rate Interpolation

When you need a rate for a term not directly on the curve:

```
Rate
5.0% ─┼─────●─────────────────────────────
      │     │
4.5% ─┼─────┼─────●───────────────────────
      │     │     │
4.3% ─┼─────┼─────┼─────────●─────────────
      │     │     │  ◄───── │ ────►
      │     │     │  Linear │ interpolation
      └─────┴─────┴─────────┴─────────────►
           1Y    2Y   3Y   5Y    Term

Rate at 3Y = 4.5% + (4.3% - 4.5%) × (3-2)/(5-2) = 4.43%
```

---

## Bond Pricing

### Clean Price vs. Dirty Price

```
┌─────────────────────────────────────────────────┐
│                                                 │
│   Dirty Price = Clean Price + Accrued Interest │
│                                                 │
│   • Clean Price: Quoted price (what you see)   │
│   • Accrued Interest: Interest earned but not  │
│     yet paid since last coupon                 │
│   • Dirty Price: Actual amount paid            │
│                                                 │
└─────────────────────────────────────────────────┘
```

### Accrued Interest Calculation

```
Last Coupon          Settlement           Next Coupon
     │                    │                    │
     ├────────────────────┼────────────────────┤
     │◄─── Days Accrued ──►│                   │
     │                    │                    │
     │◄────────── Coupon Period ──────────────►│

Accrued Interest = (Annual Coupon ÷ Frequency) × (Days Accrued ÷ Days in Period)
```

**Example:**
- Annual Coupon: $25 ($1000 × 2.5%)
- Semi-annual payment: $12.50
- 90 days since last coupon, 180 days in period
- Accrued = $12.50 × (90 ÷ 180) = $6.25

### Discounted Cash Flow Pricing

The fair price of a bond is the present value of all future cashflows:

```
           CF₁           CF₂           CF₃              CFₙ
Price = ────────── + ────────── + ────────── + ... + ──────────
        (1 + r₁)¹    (1 + r₂)²    (1 + r₃)³          (1 + rₙ)ⁿ

Where:
- CFₜ = Cashflow at time t (coupon or principal)
- rₜ  = Discount rate for term t (from yield curve)
```

### BondFoundry Implementation

```python
# Pricing engine calculates:
result = pricing_engine.price_bond(instrument, curve, as_of=date(2024, 1, 15))

print(f"Clean Price:      {result.clean_price:.4f}")   # 98.7532
print(f"Accrued Interest: {result.accrued_interest:.4f}")  # 0.3702
print(f"Dirty Price:      {result.dirty_price:.4f}")   # 99.1234
print(f"YTM:              {result.yield_to_maturity:.4%}")  # 4.85%
```

### Yield to Maturity (YTM)

The discount rate that makes the present value of cashflows equal to the current price:

```
                CF₁           CF₂              CFₙ
Price = ────────────── + ────────────── + ... + ──────────────
        (1 + YTM/f)¹    (1 + YTM/f)²          (1 + YTM/f)ⁿ

Solved iteratively using Newton-Raphson method
```

---

## Risk Metrics

### 1. DV01 (Dollar Value of 01)

The change in bond price for a 1 basis point (0.01%) change in yield.

```
DV01 = Price(yield - 0.0001) - Price(yield + 0.0001)
       ─────────────────────────────────────────────
                           2

Example:
- Price at 4.99%: $100.0453
- Price at 5.01%: $99.9547
- DV01 = ($100.0453 - $99.9547) / 2 = $0.0453

Interpretation: Bond loses $0.0453 per $100 face value per 1bp rate increase
```

### 2. Modified Duration

Percentage price change for a 1% change in yield:

```
                    1
Duration = DV01 × ────── × 10,000
                  Price

Example:
- DV01: $0.0453
- Price: $100
- Duration = 0.0453 × (1/100) × 10,000 = 4.53 years

Interpretation: 1% rate increase → ~4.53% price decrease
```

### 3. Convexity

Measures the curvature of the price-yield relationship:

```
Price
  │
  │  ●
  │   ╲
  │    ╲  Actual price curve
  │     ╲   (convex)
  │      ╲
  │       ●
  │        ╲
  │         ╲ Duration estimate
  │          ╲  (linear)
  └────────────────────────► Yield

Convexity correction improves duration estimate for large yield changes
```

### BondFoundry Implementation

```python
# Calculate risk metrics
risk = risk_engine.calculate_risk_measures(
    instrument=instrument,
    curve=curve,
    as_of=date(2024, 1, 15),
    position_size=Decimal("1000000")  # $1M position
)

print(f"DV01:     ${risk.dv01:.2f}")      # DV01: $453.00
print(f"Duration: {risk.duration:.2f}y")  # Duration: 4.53y
print(f"Convexity: {risk.convexity:.2f}") # Convexity: 23.45
```

---

## Day Count Conventions

Different markets use different methods to count days for interest calculations.

### Common Conventions

| Convention | Days in Year | Days in Month | Common Use |
|------------|--------------|---------------|------------|
| ACT/ACT | Actual | Actual | US Treasuries |
| 30/360 | 360 | 30 | US Corporate |
| ACT/360 | 360 | Actual | Money markets |
| ACT/365 | 365 | Actual | UK Gilts |

### Example: Calculating Day Fraction

For period January 15 to April 15 (90 actual days):

```python
# ACT/ACT: actual days / actual days in year
year_fraction_act_act = 90 / 365  # = 0.2466

# 30/360: assumes 30 days/month, 360 days/year
year_fraction_30_360 = 90 / 360   # = 0.2500

# ACT/360: actual days / 360
year_fraction_act_360 = 90 / 360  # = 0.2500

# ACT/365: actual days / 365
year_fraction_act_365 = 90 / 365  # = 0.2466
```

### BondFoundry Implementation

```python
# Day count is specified per instrument
instrument = Instrument(
    ...
    day_count=DayCountConvention.ACT_ACT,  # US Treasury convention
)

# Cashflow engine uses the convention for accrued interest
year_fraction = cashflow_engine.year_fraction(
    start_date=date(2024, 1, 15),
    end_date=date(2024, 4, 15),
    convention=DayCountConvention.ACT_ACT
)
```

---

## Scenarios and Stress Testing

### Parallel Shift

All rates move by the same amount:

```
Rate                              Rate
 │                                 │         +100bp
 │    ╱─────────────              │    ╱───────────── ↑
 │   ╱                            │   ╱
 │  ╱  Original curve             │  ╱
 │ ╱                              │ ╱   Original
 └────────────────►               └────────────────►
       Term                             Term

Example: +100bp parallel shift
All rates increase by 1.00%
```

### Twist (Steepening/Flattening)

Short and long rates move differently:

```
Rate                              Rate
 │         Original               │              Steeper
 │    ╱─────────────              │         ╱───────────
 │   ╱                            │        ╱
 │  ╱                             │    ╱───
 │ ╱                              │   ╱
 └────────────────►               └────────────────►
       Term                             Term

Twist: Short rates down, long rates up (or vice versa)
```

### Butterfly

Wings (short and long) vs. belly (medium-term):

```
Rate                              Rate
 │                                 │
 │    ╱─────────────              │    ╱─────╲─────────
 │   ╱   Original                 │   ╱       ╲
 │  ╱                             │  ╱         ╲
 │ ╱                              │ ╱           ────
 └────────────────►               └────────────────►
       Term                             Term

Butterfly: Wings up, belly down (or vice versa)
```

### BondFoundry Implementation

```python
# Define scenarios
scenarios = [
    ScenarioShift(name="Parallel +100bp", shift_type="parallel", magnitude=Decimal("100")),
    ScenarioShift(name="Parallel -50bp", shift_type="parallel", magnitude=Decimal("-50")),
    ScenarioShift(name="Twist +50bp", shift_type="twist", magnitude=Decimal("50")),
    ScenarioShift(name="Butterfly +25bp", shift_type="butterfly", magnitude=Decimal("25")),
]

# Run scenario analysis
for scenario in scenarios:
    pnl = risk_engine.run_scenario(instrument, curve, scenario, as_of, position_size)
    print(f"{scenario.name}: P&L = ${pnl:,.2f}")
```

### Shift Ladder

Test multiple parallel shifts at once:

```python
# Run shift ladder
ladder_results = risk_engine.run_parallel_shift_ladder(
    instrument=instrument,
    curve=curve,
    as_of=date(2024, 1, 15),
    shifts_bp=[-100, -50, -25, -10, 10, 25, 50, 100],
    position_size=Decimal("1000000")
)

# Results
#  Shift  |      P&L
# --------|------------
#  -100bp |  +$45,300
#   -50bp |  +$22,500
#   -25bp |  +$11,200
#   -10bp |   +$4,500
#   +10bp |   -$4,500
#   +25bp |  -$11,200
#   +50bp |  -$22,500
#  +100bp |  -$45,300
```

---

## Summary

| Concept | What It Is | BondFoundry Class |
|---------|------------|-------------------|
| Bond | Debt instrument | `Instrument` model |
| Yield Curve | Term structure of rates | `YieldCurve` entity |
| Clean Price | Quoted bond price | `PricingResult.clean_price` |
| Dirty Price | Settlement price | `PricingResult.dirty_price` |
| Accrued Interest | Interest since last coupon | `PricingResult.accrued_interest` |
| YTM | Single discount rate | `PricingResult.yield_to_maturity` |
| DV01 | Price sensitivity to rates | `RiskMeasures.dv01` |
| Duration | Percentage sensitivity | `RiskMeasures.duration` |
| Scenario | Hypothetical rate change | `ScenarioShift` entity |

## Next Steps

- [Architecture Overview](./architecture-overview.md) - Understand system design
- [API Tutorial](./api-tutorial.md) - Hands-on examples
- [Glossary](./glossary.md) - Quick reference for terms

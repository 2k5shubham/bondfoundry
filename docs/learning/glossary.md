# Glossary of Fixed Income Terms

Quick reference for fixed income and BondFoundry terminology.

---

## A

### Accrued Interest
Interest that has accumulated since the last coupon payment date but has not yet been paid. When buying a bond, the buyer pays the seller accrued interest in addition to the clean price.

**Formula:** `Accrued = (Coupon Payment) × (Days Since Last Coupon / Days in Coupon Period)`

**BondFoundry:** `PricingResult.accrued_interest`

### ACT/ACT
A day count convention that uses the actual number of days in both the numerator and denominator. Common for US Treasuries.

**BondFoundry:** `DayCountConvention.ACT_ACT`

### ACT/360
A day count convention using actual days elapsed divided by 360. Common in money markets.

**BondFoundry:** `DayCountConvention.ACT_360`

---

## B

### Basis Point (bp)
One hundredth of a percentage point (0.01%). Used to express small changes in interest rates.

**Example:** 50 basis points = 0.50%

### Bond
A debt security where the issuer owes the holder periodic interest payments (coupons) and repayment of principal at maturity.

**BondFoundry:** `Instrument` model

### Butterfly Shift
A non-parallel yield curve movement where short and long-term rates move in one direction while medium-term rates move in the opposite direction.

**BondFoundry:** `ScenarioShift(shift_type="butterfly")`

---

## C

### Clean Price
The quoted price of a bond excluding accrued interest. This is what you see in price quotes.

**Formula:** `Clean Price = Dirty Price - Accrued Interest`

**BondFoundry:** `PricingResult.clean_price`

### Convexity
A measure of the curvature in the relationship between bond prices and yields. Higher convexity means the price-yield relationship is more curved, benefiting the holder when rates change.

**BondFoundry:** `RiskMeasures.convexity`

### Coupon
The periodic interest payment made by a bond issuer to bondholders.

**Example:** A 5% annual coupon on $1,000 face value = $50 per year

**BondFoundry:** `Instrument.coupon` (as annual percentage)

### Coupon Frequency
How often coupon payments are made.

| Frequency | Payments/Year |
|-----------|---------------|
| Annual | 1 |
| Semiannual | 2 |
| Quarterly | 4 |
| Monthly | 12 |

**BondFoundry:** `CouponFrequency` enum

### CS01 (Credit Spread Duration)
The change in bond price for a 1 basis point change in credit spread. Similar to DV01 but for credit risk.

### Curve (Yield Curve)
A graph showing the relationship between interest rates and time to maturity for bonds of similar credit quality.

**BondFoundry:** `YieldCurve` entity

---

## D

### Day Count Convention
The method used to calculate the fraction of a year between two dates for interest calculations.

**BondFoundry:** `DayCountConvention` enum

### Dirty Price
The actual price paid for a bond, including accrued interest. Also called "full price" or "invoice price."

**Formula:** `Dirty Price = Clean Price + Accrued Interest`

**BondFoundry:** `PricingResult.dirty_price`

### Discount Factor
The present value of $1 received at a future date.

**Formula:** `DF = 1 / (1 + r)^t`

### Duration (Modified Duration)
The percentage change in bond price for a 1% change in yield. Measures interest rate sensitivity.

**Example:** Duration of 5 years = 1% rate increase causes ~5% price decrease

**BondFoundry:** `RiskMeasures.duration`

### DV01 (Dollar Value of 01)
The change in bond price for a 1 basis point (0.01%) change in yield. Also called "PV01" or "price value of a basis point."

**Example:** DV01 of $45 = Bond loses $45 for each 1bp rate increase

**BondFoundry:** `RiskMeasures.dv01`

---

## E

### EOD (End of Day)
The daily process of valuing all positions and calculating risk metrics at market close.

**BondFoundry:** `EODWorkflowService.run_eod_valuation()`

---

## F

### Face Value (Par Value)
The nominal value of a bond, typically $100 or $1,000. The amount repaid at maturity.

**BondFoundry:** `Instrument.face_value`

### Flat Curve
A yield curve where short-term and long-term rates are approximately equal.

### Forward Rate
The interest rate implied by current spot rates for a future period.

**Example:** 1-year rate starting in 2 years (2y1y forward)

---

## I

### Interpolation
The process of estimating rates for tenors not directly available on the yield curve.

**BondFoundry:** `YieldCurve.get_rate(term)` uses linear interpolation

### Inverted Curve
A yield curve where short-term rates are higher than long-term rates. Often signals economic recession.

### ISIN
International Securities Identification Number. A 12-character alphanumeric code that uniquely identifies a security.

**Format:** `CC + NSIN + Check Digit` (e.g., US912828XG55)

**BondFoundry:** `Instrument.isin`

---

## L

### Long Position
Owning a security, benefiting when its price increases.

**BondFoundry:** `Position.is_long`

---

## M

### Macaulay Duration
The weighted average time to receive the bond's cashflows, weighted by present value. Modified duration = Macaulay duration / (1 + yield/frequency).

### Mark-to-Market (MTM)
The process of valuing positions at current market prices.

### Maturity Date
The date when the bond's principal is repaid and the bond expires.

**BondFoundry:** `Instrument.maturity_date`

---

## N

### Normal Curve
An upward-sloping yield curve where long-term rates are higher than short-term rates. The typical shape reflecting term premium.

---

## P

### Par
A bond trading at exactly its face value (price = 100). Occurs when coupon rate equals yield.

### Parallel Shift
A yield curve movement where all rates move by the same amount.

**BondFoundry:** `ScenarioShift(shift_type="parallel")`

### Position
A holding of a security, either long (owned) or short (borrowed and sold).

**BondFoundry:** `Position` model

### Present Value (PV)
The current value of future cashflows, discounted at an appropriate rate.

**Formula:** `PV = CF / (1 + r)^t`

---

## R

### Rate
Interest rate, typically expressed as an annual percentage. In BondFoundry, rates are stored as decimals (5% = 0.05).

---

## S

### Scenario Analysis
Testing portfolio value changes under hypothetical market conditions.

**BondFoundry:** `risk_engine.run_scenario()`

### Settlement Date
The date when bond ownership transfers and payment is made. Typically T+1 or T+2 (1-2 business days after trade date).

**BondFoundry:** `Trade.settle_date`

### Shift Ladder
A series of parallel yield curve shifts to analyze P&L sensitivity.

**BondFoundry:** `risk_engine.run_parallel_shift_ladder()`

### Short Position
Selling a borrowed security, benefiting when its price decreases.

**BondFoundry:** `Position.is_short`

### Spot Rate
The interest rate for immediate (spot) borrowing/lending for a specific term.

### Spread
The difference between two interest rates. Common spreads:
- **Credit spread:** Corporate bond yield minus Treasury yield
- **Bid-ask spread:** Difference between buy and sell prices

### Steepening
A yield curve movement where the difference between long and short-term rates increases.

---

## T

### Tenor
The time remaining until a bond matures or until a curve point's maturity.

**BondFoundry:** `CurvePoint.term`

### Trade Date
The date when a trade is executed.

**BondFoundry:** `Trade.trade_date`

### Treasury
Government bonds, considered risk-free in their local currency:
- **T-Bills:** < 1 year maturity
- **T-Notes:** 2-10 year maturity
- **T-Bonds:** > 10 year maturity

### Twist
A yield curve movement where short and long-term rates move in opposite directions.

**BondFoundry:** `ScenarioShift(shift_type="twist")`

---

## Y

### Yield
The return on a bond investment. Multiple measures exist:
- **Current yield:** Annual coupon / Price
- **Yield to Maturity (YTM):** Total return if held to maturity

### Yield Curve
See [Curve](#curve-yield-curve)

### Yield to Maturity (YTM)
The internal rate of return if a bond is held to maturity, assuming all coupons are reinvested at the same rate.

**BondFoundry:** `PricingResult.yield_to_maturity`

---

## Z

### Zero Coupon Bond
A bond that pays no periodic coupons, sold at a discount and redeemed at face value.

**BondFoundry:** `Instrument(coupon=0)`

### Zero Rate (Spot Rate)
The yield on a zero-coupon bond of a given maturity.

---

## Quick Reference Table

| Term | Definition | BondFoundry |
|------|------------|-------------|
| Accrued Interest | Interest since last coupon | `PricingResult.accrued_interest` |
| Clean Price | Price without accrued | `PricingResult.clean_price` |
| Dirty Price | Price with accrued | `PricingResult.dirty_price` |
| Duration | Price sensitivity (%) | `RiskMeasures.duration` |
| DV01 | Price sensitivity ($) | `RiskMeasures.dv01` |
| Face Value | Principal amount | `Instrument.face_value` |
| ISIN | Security identifier | `Instrument.isin` |
| YTM | Return if held to maturity | `PricingResult.yield_to_maturity` |

---

## See Also

- [Domain Concepts](./domain-concepts.md) - Detailed explanations with examples
- [API Tutorial](./api-tutorial.md) - Hands-on usage
- [Architecture Overview](./architecture-overview.md) - System design

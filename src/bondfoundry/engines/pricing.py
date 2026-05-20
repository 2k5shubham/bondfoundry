"""Bond pricing engine."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional

from ..domain.entities import Cashflow, PricingResult, YieldCurve
from ..models.instrument import Instrument
from .cashflow import CashflowEngine


class BondPricingEngine:
    """Engine for bond pricing calculations.

    Calculates clean price, dirty price, accrued interest, and yield to maturity
    using discounted cashflow methodology.
    """

    def __init__(self, cashflow_engine: Optional[CashflowEngine] = None) -> None:
        """Initialize pricing engine.

        Args:
            cashflow_engine: Cashflow generator (created if not provided)
        """
        self.cashflow_engine = cashflow_engine or CashflowEngine()

    def price_bond(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        settlement_date: Optional[date] = None,
    ) -> PricingResult:
        """Price a bond using the given yield curve.

        Args:
            instrument: Bond instrument to price
            curve: Yield curve for discounting
            as_of: Valuation date
            settlement_date: Settlement date (defaults to as_of + 2 business days)

        Returns:
            PricingResult with clean price, dirty price, accrued interest
        """
        # Default settlement is T+2
        if settlement_date is None:
            settlement_date = self._add_business_days(as_of, 2)

        # Generate future cashflows
        cashflows = self.cashflow_engine.generate_cashflows(instrument, settlement_date)

        if not cashflows:
            # No future cashflows - bond has matured
            return PricingResult(
                isin=instrument.isin,
                as_of=as_of,
                clean_price=Decimal("0"),
                dirty_price=Decimal("0"),
                accrued_interest=Decimal("0"),
                yield_to_maturity=None,
            )

        # Calculate dirty price (PV of all cashflows)
        dirty_price = self._calculate_present_value(
            cashflows, curve, settlement_date, instrument
        )

        # Calculate accrued interest
        accrued = self.cashflow_engine.calculate_accrued_interest(
            instrument, settlement_date
        )

        # Clean price = dirty price - accrued interest
        clean_price = dirty_price - accrued

        # Normalize to price per 100 face value
        face_value = instrument.face_value
        clean_price_100 = (clean_price / face_value * Decimal("100")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        dirty_price_100 = (dirty_price / face_value * Decimal("100")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        accrued_100 = (accrued / face_value * Decimal("100")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

        # Calculate YTM using clean price
        ytm = self._calculate_ytm(instrument, clean_price_100, settlement_date)

        return PricingResult(
            isin=instrument.isin,
            as_of=as_of,
            clean_price=clean_price_100,
            dirty_price=dirty_price_100,
            accrued_interest=accrued_100,
            yield_to_maturity=ytm,
        )

    def price_from_yield(
        self,
        instrument: Instrument,
        yield_rate: Decimal,
        as_of: date,
        settlement_date: Optional[date] = None,
    ) -> PricingResult:
        """Price a bond using a specific yield rate.

        Args:
            instrument: Bond instrument to price
            yield_rate: Yield to maturity as decimal (e.g., 0.05 for 5%)
            as_of: Valuation date
            settlement_date: Settlement date

        Returns:
            PricingResult with calculated prices
        """
        if settlement_date is None:
            settlement_date = self._add_business_days(as_of, 2)

        # Generate cashflows
        cashflows = self.cashflow_engine.generate_cashflows(instrument, settlement_date)

        if not cashflows:
            return PricingResult(
                isin=instrument.isin,
                as_of=as_of,
                clean_price=Decimal("0"),
                dirty_price=Decimal("0"),
                accrued_interest=Decimal("0"),
                yield_to_maturity=yield_rate,
            )

        # Calculate dirty price using flat yield
        dirty_price = self._calculate_pv_from_yield(
            cashflows, yield_rate, settlement_date, instrument
        )

        accrued = self.cashflow_engine.calculate_accrued_interest(
            instrument, settlement_date
        )

        clean_price = dirty_price - accrued

        # Normalize to per 100 face value
        face_value = instrument.face_value
        clean_price_100 = (clean_price / face_value * Decimal("100")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        dirty_price_100 = (dirty_price / face_value * Decimal("100")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        accrued_100 = (accrued / face_value * Decimal("100")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

        return PricingResult(
            isin=instrument.isin,
            as_of=as_of,
            clean_price=clean_price_100,
            dirty_price=dirty_price_100,
            accrued_interest=accrued_100,
            yield_to_maturity=yield_rate,
        )

    def _calculate_present_value(
        self,
        cashflows: List[Cashflow],
        curve: YieldCurve,
        settlement_date: date,
        instrument: Instrument,
    ) -> Decimal:
        """Calculate present value of cashflows using curve rates.

        Args:
            cashflows: List of future cashflows
            curve: Yield curve for discounting
            settlement_date: Settlement/valuation date
            instrument: Bond instrument (for day count)

        Returns:
            Present value as Decimal
        """
        pv = Decimal("0")

        for cf in cashflows:
            # Calculate time to cashflow in years
            years_to_cf = self.cashflow_engine.year_fraction(
                settlement_date, cf.payment_date, instrument.day_count
            )

            if years_to_cf <= 0:
                continue

            # Get discount rate from curve
            rate = curve.get_rate(years_to_cf)

            # Discount factor = 1 / (1 + r)^t
            discount_factor = Decimal("1") / (
                (Decimal("1") + rate) ** years_to_cf
            )

            pv += cf.amount * discount_factor

        return pv.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def _calculate_pv_from_yield(
        self,
        cashflows: List[Cashflow],
        yield_rate: Decimal,
        settlement_date: date,
        instrument: Instrument,
    ) -> Decimal:
        """Calculate present value using a flat yield rate.

        Args:
            cashflows: List of future cashflows
            yield_rate: Flat yield rate as decimal
            settlement_date: Settlement date
            instrument: Bond instrument

        Returns:
            Present value as Decimal
        """
        pv = Decimal("0")

        for cf in cashflows:
            years_to_cf = self.cashflow_engine.year_fraction(
                settlement_date, cf.payment_date, instrument.day_count
            )

            if years_to_cf <= 0:
                continue

            discount_factor = Decimal("1") / (
                (Decimal("1") + yield_rate) ** years_to_cf
            )

            pv += cf.amount * discount_factor

        return pv.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def _calculate_ytm(
        self,
        instrument: Instrument,
        clean_price: Decimal,
        settlement_date: date,
        tolerance: Decimal = Decimal("0.00001"),
        max_iterations: int = 100,
    ) -> Optional[Decimal]:
        """Calculate yield to maturity using Newton-Raphson method.

        Args:
            instrument: Bond instrument
            clean_price: Clean price per 100 face value
            settlement_date: Settlement date
            tolerance: Convergence tolerance
            max_iterations: Maximum iterations

        Returns:
            Yield to maturity as decimal, or None if not converged
        """
        # Initial guess based on coupon rate
        ytm = instrument.coupon / Decimal("100")

        # Generate cashflows once
        cashflows = self.cashflow_engine.generate_cashflows(instrument, settlement_date)

        if not cashflows:
            return None

        # Target price (convert from per 100 to actual)
        target_dirty = clean_price * instrument.face_value / Decimal("100")
        target_dirty += self.cashflow_engine.calculate_accrued_interest(
            instrument, settlement_date
        )

        for _ in range(max_iterations):
            # Calculate price at current yield
            pv = self._calculate_pv_from_yield(
                cashflows, ytm, settlement_date, instrument
            )

            # Calculate derivative (dP/dy)
            dpv = self._calculate_pv_derivative(
                cashflows, ytm, settlement_date, instrument
            )

            if abs(dpv) < Decimal("0.0001"):
                break

            # Newton-Raphson step
            diff = pv - target_dirty
            if abs(diff) < tolerance:
                return ytm.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

            ytm = ytm - diff / dpv

            # Bound check
            if ytm < Decimal("-0.1") or ytm > Decimal("1"):
                break

        return ytm.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def _calculate_pv_derivative(
        self,
        cashflows: List[Cashflow],
        yield_rate: Decimal,
        settlement_date: date,
        instrument: Instrument,
    ) -> Decimal:
        """Calculate derivative of PV with respect to yield.

        Args:
            cashflows: List of cashflows
            yield_rate: Current yield rate
            settlement_date: Settlement date
            instrument: Bond instrument

        Returns:
            dPV/dy as Decimal
        """
        dpv = Decimal("0")

        for cf in cashflows:
            years_to_cf = self.cashflow_engine.year_fraction(
                settlement_date, cf.payment_date, instrument.day_count
            )

            if years_to_cf <= 0:
                continue

            # d/dy [CF / (1+y)^t] = -t * CF / (1+y)^(t+1)
            discount_factor = Decimal("1") / (
                (Decimal("1") + yield_rate) ** (years_to_cf + Decimal("1"))
            )

            dpv -= years_to_cf * cf.amount * discount_factor

        return dpv

    @staticmethod
    def _add_business_days(start_date: date, days: int) -> date:
        """Add business days to a date (simple weekend skip).

        Args:
            start_date: Starting date
            days: Number of business days to add

        Returns:
            Resulting date
        """
        result = start_date
        added = 0

        while added < days:
            result = result + __import__("datetime").timedelta(days=1)
            # Skip weekends (5=Saturday, 6=Sunday)
            if result.weekday() < 5:
                added += 1

        return result

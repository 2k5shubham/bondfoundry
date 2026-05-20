"""Bond risk calculation engine."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from ..domain.entities import (
    CurvePoint,
    KeyRateDuration,
    RiskMeasures,
    ScenarioShift,
    YieldCurve,
)
from ..models.instrument import Instrument
from .cashflow import CashflowEngine
from .pricing import BondPricingEngine


class BondRiskEngine:
    """Engine for bond risk calculations.

    Calculates DV01, modified duration, convexity, and scenario P&L
    using standard fixed-income risk methodologies.
    """

    # Basis point shift for DV01 calculation
    BP_SHIFT = Decimal("0.0001")  # 1 basis point

    def __init__(
        self,
        pricing_engine: BondPricingEngine | None = None,
        cashflow_engine: CashflowEngine | None = None,
    ) -> None:
        """Initialize risk engine.

        Args:
            pricing_engine: Pricing engine instance
            cashflow_engine: Cashflow engine instance
        """
        self.cashflow_engine = cashflow_engine or CashflowEngine()
        self.pricing_engine = pricing_engine or BondPricingEngine(self.cashflow_engine)

    def calculate_dv01(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        position_size: Decimal = Decimal("1"),
    ) -> Decimal:
        """Calculate DV01 (dollar value of 1 basis point).

        DV01 measures the change in value for a 1bp parallel shift in rates.

        Args:
            instrument: Bond instrument
            curve: Yield curve
            as_of: Valuation date
            position_size: Position notional (default 1)

        Returns:
            DV01 in dollar terms
        """
        # Price at current rates
        base_result = self.pricing_engine.price_bond(instrument, curve, as_of)
        base_price = base_result.dirty_price

        # Price with +1bp shift
        shifted_curve = self._shift_curve(curve, self.BP_SHIFT)
        shifted_result = self.pricing_engine.price_bond(instrument, shifted_curve, as_of)
        shifted_price = shifted_result.dirty_price

        # DV01 = -dP for +1bp (negative because price falls when rates rise)
        price_change = shifted_price - base_price

        # Scale by position size and face value
        dv01 = -price_change * position_size * instrument.face_value / Decimal("100")

        return dv01.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def calculate_duration(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
    ) -> Decimal:
        """Calculate modified duration.

        Modified duration measures percentage price sensitivity to yield changes.

        Args:
            instrument: Bond instrument
            curve: Yield curve
            as_of: Valuation date

        Returns:
            Modified duration in years
        """
        # Price at current rates
        base_result = self.pricing_engine.price_bond(instrument, curve, as_of)
        base_price = base_result.dirty_price

        if base_price <= 0:
            return Decimal("0")

        # Price with small shift up and down
        shift = Decimal("0.001")  # 10bp for better numerical stability

        up_curve = self._shift_curve(curve, shift)
        down_curve = self._shift_curve(curve, -shift)

        up_result = self.pricing_engine.price_bond(instrument, up_curve, as_of)
        down_result = self.pricing_engine.price_bond(instrument, down_curve, as_of)

        # Modified duration = -(dP/P) / dy
        # Using central difference: dP = (P_down - P_up) / 2
        price_diff = down_result.dirty_price - up_result.dirty_price
        duration = price_diff / (Decimal("2") * shift * base_price)

        return duration.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def calculate_convexity(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
    ) -> Decimal:
        """Calculate convexity.

        Convexity measures the curvature of price-yield relationship.

        Args:
            instrument: Bond instrument
            curve: Yield curve
            as_of: Valuation date

        Returns:
            Convexity measure
        """
        base_result = self.pricing_engine.price_bond(instrument, curve, as_of)
        base_price = base_result.dirty_price

        if base_price <= 0:
            return Decimal("0")

        # Use 10bp shifts
        shift = Decimal("0.001")

        up_curve = self._shift_curve(curve, shift)
        down_curve = self._shift_curve(curve, -shift)

        up_result = self.pricing_engine.price_bond(instrument, up_curve, as_of)
        down_result = self.pricing_engine.price_bond(instrument, down_curve, as_of)

        # Convexity = (P_up + P_down - 2*P_base) / (P_base * dy^2)
        numerator = (
            up_result.dirty_price
            + down_result.dirty_price
            - Decimal("2") * base_price
        )
        denominator = base_price * shift * shift

        if denominator == 0:
            return Decimal("0")

        convexity = numerator / denominator

        return convexity.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def calculate_spread_dv01(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        position_size: Decimal = Decimal("1"),
    ) -> Decimal:
        """Calculate Spread DV01 (CS01) - credit spread sensitivity.

        Spread DV01 measures the change in value for a 1bp change in credit spread.
        For fixed rate bonds, this is similar to rate DV01 but conceptually represents
        sensitivity to spread widening/tightening.

        For floating rate notes, spread DV01 is the primary risk measure since
        rate risk resets with each coupon period.

        Args:
            instrument: Bond instrument
            curve: Yield curve
            as_of: Valuation date
            position_size: Position notional (default 1)

        Returns:
            Spread DV01 in dollar terms
        """
        # For floating rate notes, calculate based on spread sensitivity
        # For fixed rate bonds, spread DV01 approximates the discounted
        # present value change from a 1bp spread move

        # Price at current rates
        base_result = self.pricing_engine.price_bond(instrument, curve, as_of)
        base_price = base_result.dirty_price

        # Apply 1bp spread shift to the curve (same as rate shift for fixed bonds)
        # For FRNs, we assume the reference rate stays constant and only spread moves
        shifted_curve = self._shift_curve(curve, self.BP_SHIFT)
        shifted_result = self.pricing_engine.price_bond(instrument, shifted_curve, as_of)
        shifted_price = shifted_result.dirty_price

        # Spread DV01 = -dP for +1bp spread (negative because price falls when spread widens)
        price_change = shifted_price - base_price

        # Scale by position size and face value
        spread_dv01 = -price_change * position_size * instrument.face_value / Decimal("100")

        return spread_dv01.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    # Standard key rate tenors for bucket analysis
    DEFAULT_KEY_RATE_TENORS = [
        Decimal("0.5"),   # 6M
        Decimal("1"),     # 1Y
        Decimal("2"),     # 2Y
        Decimal("3"),     # 3Y
        Decimal("5"),     # 5Y
        Decimal("7"),     # 7Y
        Decimal("10"),    # 10Y
        Decimal("20"),    # 20Y
        Decimal("30"),    # 30Y
    ]

    def calculate_key_rate_durations(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        position_size: Decimal = Decimal("1"),
        tenors: list[Decimal] | None = None,
    ) -> list[KeyRateDuration]:
        """Calculate key rate durations for specific tenor buckets.

        Key rate duration measures the sensitivity of bond price to a 1bp shift
        at a specific point on the yield curve, keeping other points unchanged.
        This provides granular insight into where rate risk is concentrated.

        Args:
            instrument: Bond instrument
            curve: Yield curve
            as_of: Valuation date
            position_size: Position notional (default 1)
            tenors: List of tenors to calculate KRDs for (default: standard buckets)

        Returns:
            List of KeyRateDuration for each tenor bucket
        """
        if tenors is None:
            tenors = self.DEFAULT_KEY_RATE_TENORS

        # Get base price
        base_result = self.pricing_engine.price_bond(instrument, curve, as_of)
        base_price = base_result.dirty_price

        if base_price <= 0:
            return []

        key_rate_durations: list[KeyRateDuration] = []

        for tenor in tenors:
            # Shift only this tenor point by 1bp
            shifted_curve = self._shift_single_tenor(curve, tenor, self.BP_SHIFT)
            shifted_result = self.pricing_engine.price_bond(
                instrument, shifted_curve, as_of
            )
            shifted_price = shifted_result.dirty_price

            # Calculate key rate duration at this tenor
            # KRD = -(dP/P) / dy for this specific tenor
            price_change = shifted_price - base_price

            # Duration contribution (percentage sensitivity)
            krd = -price_change / (base_price * self.BP_SHIFT)

            # DV01 contribution (dollar sensitivity)
            krd_dv01 = (
                -price_change * position_size * instrument.face_value / Decimal("100")
            )

            key_rate_durations.append(
                KeyRateDuration(
                    tenor=tenor,
                    duration=krd.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
                    dv01=krd_dv01.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
                )
            )

        return key_rate_durations

    def _shift_single_tenor(
        self,
        curve: YieldCurve,
        target_tenor: Decimal,
        shift: Decimal,
    ) -> YieldCurve:
        """Shift a single tenor point on the curve.

        Uses triangular interpolation: the shift peaks at the target tenor
        and linearly decays to zero at adjacent tenors.

        Args:
            curve: Original yield curve
            target_tenor: Tenor to shift
            shift: Shift amount in decimal (e.g., 0.0001 for 1bp)

        Returns:
            New curve with single tenor shifted
        """
        sorted_points = sorted(curve.points, key=lambda p: p.term)
        available_tenors = [p.term for p in sorted_points]

        # Find adjacent tenors for triangular interpolation
        lower_tenor = None
        upper_tenor = None
        for t in available_tenors:
            if t < target_tenor:
                lower_tenor = t
            elif t > target_tenor and upper_tenor is None:
                upper_tenor = t
                break

        shifted_points = []
        for p in sorted_points:
            # Calculate weight for this point
            weight = Decimal("0")

            if p.term == target_tenor:
                weight = Decimal("1")
            elif lower_tenor is not None and upper_tenor is not None:
                # Triangular weighting
                if lower_tenor <= p.term <= target_tenor:
                    if target_tenor != lower_tenor:
                        weight = (p.term - lower_tenor) / (target_tenor - lower_tenor)
                elif target_tenor <= p.term <= upper_tenor:
                    if upper_tenor != target_tenor:
                        weight = (upper_tenor - p.term) / (upper_tenor - target_tenor)
            elif lower_tenor is None and p.term <= target_tenor:
                # No lower bound - flat weight up to target
                weight = Decimal("1")
            elif upper_tenor is None and p.term >= target_tenor:
                # No upper bound - flat weight from target
                weight = Decimal("1")

            point_shift = shift * weight
            shifted_points.append(
                CurvePoint(
                    term=p.term,
                    rate=p.rate + point_shift,
                    maturity_date=p.maturity_date,
                )
            )

        return YieldCurve(
            date=curve.date,
            currency=curve.currency,
            points=shifted_points,
            type=curve.type,
        )

    def calculate_risk_measures(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        position_size: Decimal = Decimal("1"),
        include_key_rate_durations: bool = False,
    ) -> RiskMeasures:
        """Calculate comprehensive risk measures for a bond.

        Args:
            instrument: Bond instrument
            curve: Yield curve
            as_of: Valuation date
            position_size: Position notional
            include_key_rate_durations: Whether to calculate KRDs (more expensive)

        Returns:
            RiskMeasures with DV01, duration, convexity, spread_dv01, and optionally KRDs
        """
        dv01 = self.calculate_dv01(instrument, curve, as_of, position_size)
        duration = self.calculate_duration(instrument, curve, as_of)
        convexity = self.calculate_convexity(instrument, curve, as_of)
        spread_dv01 = self.calculate_spread_dv01(instrument, curve, as_of, position_size)

        key_rate_durations = None
        if include_key_rate_durations:
            key_rate_durations = self.calculate_key_rate_durations(
                instrument, curve, as_of, position_size
            )

        return RiskMeasures(
            dv01=dv01,
            duration=duration,
            convexity=convexity,
            spread_dv01=spread_dv01,
            key_rate_durations=key_rate_durations,
        )

    def run_scenario(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        shift: ScenarioShift,
        as_of: date,
        position_size: Decimal = Decimal("1"),
    ) -> Decimal:
        """Run scenario analysis on a single instrument.

        Args:
            instrument: Bond instrument
            curve: Base yield curve
            shift: Scenario shift to apply
            as_of: Valuation date
            position_size: Position notional

        Returns:
            Scenario P&L in dollar terms
        """
        # Base price
        base_result = self.pricing_engine.price_bond(instrument, curve, as_of)
        base_value = (
            base_result.dirty_price * position_size * instrument.face_value / Decimal("100")
        )

        # Shifted price
        shifted_curve = self._apply_scenario_shift(curve, shift)
        shifted_result = self.pricing_engine.price_bond(instrument, shifted_curve, as_of)
        shifted_value = (
            shifted_result.dirty_price * position_size * instrument.face_value / Decimal("100")
        )

        pnl = shifted_value - base_value
        return pnl.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def run_parallel_shift_ladder(
        self,
        instrument: Instrument,
        curve: YieldCurve,
        as_of: date,
        shifts_bp: list[int] | None = None,
        position_size: Decimal = Decimal("1"),
    ) -> dict[int, Decimal]:
        """Run parallel shift ladder analysis.

        Args:
            instrument: Bond instrument
            curve: Base yield curve
            as_of: Valuation date
            shifts_bp: List of shifts in basis points
            position_size: Position notional

        Returns:
            Dictionary mapping shift (bp) to P&L
        """
        if shifts_bp is None:
            shifts_bp = [-100, -50, -25, -10, 10, 25, 50, 100]
        results: dict[int, Decimal] = {}

        for shift_bp in shifts_bp:
            shift = ScenarioShift(
                name=f"{shift_bp:+d}bp",
                shift_type="parallel",
                magnitude=Decimal(shift_bp),
            )
            pnl = self.run_scenario(instrument, curve, shift, as_of, position_size)
            results[shift_bp] = pnl

        return results

    def _shift_curve(self, curve: YieldCurve, shift: Decimal) -> YieldCurve:
        """Apply a parallel shift to a yield curve.

        Args:
            curve: Original yield curve
            shift: Shift amount in decimal (e.g., 0.0001 for 1bp)

        Returns:
            New shifted yield curve
        """
        shifted_points = [
            CurvePoint(
                term=p.term,
                rate=p.rate + shift,
                maturity_date=p.maturity_date,
            )
            for p in curve.points
        ]

        return YieldCurve(
            date=curve.date,
            currency=curve.currency,
            points=shifted_points,
            type=curve.type,
        )

    def _apply_scenario_shift(
        self,
        curve: YieldCurve,
        shift: ScenarioShift,
    ) -> YieldCurve:
        """Apply a scenario shift to a yield curve.

        Args:
            curve: Original yield curve
            shift: Scenario shift specification

        Returns:
            Shifted yield curve
        """
        # Convert basis points to decimal
        shift_decimal = shift.magnitude / Decimal("10000")

        if shift.shift_type == "parallel":
            return self._shift_curve(curve, shift_decimal)

        elif shift.shift_type == "twist":
            # Twist: short end down, long end up (or vice versa)
            # Linear interpolation from -shift at 0Y to +shift at 30Y
            shifted_points = []
            for p in curve.points:
                # Normalize term to 0-1 range over 30 years
                term_factor = float(p.term) / 30.0
                point_shift = shift_decimal * Decimal(str(2 * term_factor - 1))
                shifted_points.append(
                    CurvePoint(
                        term=p.term,
                        rate=p.rate + point_shift,
                        maturity_date=p.maturity_date,
                    )
                )
            return YieldCurve(
                date=curve.date,
                currency=curve.currency,
                points=shifted_points,
                type=curve.type,
            )

        elif shift.shift_type == "butterfly":
            # Butterfly: middle of curve moves opposite to wings
            shifted_points = []
            for p in curve.points:
                # Peak at 5-7 year point
                term_float = float(p.term)
                if term_float <= 2:
                    factor = Decimal("1")  # Short end up
                elif term_float <= 10:
                    # Middle down
                    factor = Decimal("-1") * (Decimal("1") - abs(Decimal(str(term_float)) - Decimal("6")) / Decimal("4"))
                else:
                    factor = Decimal("1")  # Long end up

                point_shift = shift_decimal * factor
                shifted_points.append(
                    CurvePoint(
                        term=p.term,
                        rate=p.rate + point_shift,
                        maturity_date=p.maturity_date,
                    )
                )
            return YieldCurve(
                date=curve.date,
                currency=curve.currency,
                points=shifted_points,
                type=curve.type,
            )

        elif shift.shift_type == "custom" and shift.term_structure:
            # Custom shift with term-specific adjustments
            shifted_points = []
            for p in curve.points:
                custom_shift = shift.term_structure.get(p.term, Decimal("0"))
                custom_shift_decimal = custom_shift / Decimal("10000")
                shifted_points.append(
                    CurvePoint(
                        term=p.term,
                        rate=p.rate + custom_shift_decimal,
                        maturity_date=p.maturity_date,
                    )
                )
            return YieldCurve(
                date=curve.date,
                currency=curve.currency,
                points=shifted_points,
                type=curve.type,
            )

        else:
            # Default to parallel
            return self._shift_curve(curve, shift_decimal)

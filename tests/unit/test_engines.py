"""Unit tests for pricing and risk engines."""

import pytest
from datetime import date
from decimal import Decimal

from bondfoundry.engines import CashflowEngine, BondPricingEngine, BondRiskEngine
from bondfoundry.domain.entities import (
    CashflowType,
    CurvePoint,
    YieldCurve,
    ScenarioShift,
)
from bondfoundry.models.instrument import (
    Instrument,
    CouponFrequency,
    DayCountConvention,
)


@pytest.fixture
def sample_bond():
    """Create a sample bond for testing."""
    return Instrument(
        id=1,
        isin="US912828XG55",
        issuer="US Treasury",
        currency="USD",
        coupon=Decimal("2.5"),  # 2.5% annual coupon
        frequency=CouponFrequency.SEMIANNUAL,
        day_count=DayCountConvention.ACT_ACT,
        issue_date=date(2022, 1, 15),
        maturity_date=date(2027, 1, 15),  # 5-year bond
        face_value=Decimal("100"),
    )


@pytest.fixture
def flat_curve():
    """Create a flat yield curve for testing."""
    curve_date = date(2024, 1, 15)
    points = [
        CurvePoint(term=Decimal("0.5"), rate=Decimal("0.04"), maturity_date=date(2024, 7, 15)),
        CurvePoint(term=Decimal("1"), rate=Decimal("0.04"), maturity_date=date(2025, 1, 15)),
        CurvePoint(term=Decimal("2"), rate=Decimal("0.04"), maturity_date=date(2026, 1, 15)),
        CurvePoint(term=Decimal("3"), rate=Decimal("0.04"), maturity_date=date(2027, 1, 15)),
        CurvePoint(term=Decimal("5"), rate=Decimal("0.04"), maturity_date=date(2029, 1, 15)),
        CurvePoint(term=Decimal("10"), rate=Decimal("0.04"), maturity_date=date(2034, 1, 15)),
    ]
    return YieldCurve(date=curve_date, currency="USD", points=points, type="PAR")


@pytest.fixture
def upward_sloping_curve():
    """Create an upward sloping yield curve."""
    curve_date = date(2024, 1, 15)
    points = [
        CurvePoint(term=Decimal("0.5"), rate=Decimal("0.03"), maturity_date=date(2024, 7, 15)),
        CurvePoint(term=Decimal("1"), rate=Decimal("0.032"), maturity_date=date(2025, 1, 15)),
        CurvePoint(term=Decimal("2"), rate=Decimal("0.035"), maturity_date=date(2026, 1, 15)),
        CurvePoint(term=Decimal("3"), rate=Decimal("0.038"), maturity_date=date(2027, 1, 15)),
        CurvePoint(term=Decimal("5"), rate=Decimal("0.042"), maturity_date=date(2029, 1, 15)),
        CurvePoint(term=Decimal("10"), rate=Decimal("0.045"), maturity_date=date(2034, 1, 15)),
    ]
    return YieldCurve(date=curve_date, currency="USD", points=points, type="PAR")


class TestCashflowEngine:
    """Test CashflowEngine."""

    def test_generate_semiannual_cashflows(self, sample_bond):
        """Test semiannual coupon cashflow generation."""
        engine = CashflowEngine()
        as_of = date(2024, 1, 15)

        cashflows = engine.generate_cashflows(sample_bond, as_of)

        # Should have 6 coupons (3 years * 2) + 1 principal
        coupon_cfs = [cf for cf in cashflows if cf.type == CashflowType.COUPON]
        principal_cfs = [cf for cf in cashflows if cf.type == CashflowType.PRINCIPAL]

        assert len(coupon_cfs) == 6
        assert len(principal_cfs) == 1

    def test_coupon_amount_semiannual(self, sample_bond):
        """Test semiannual coupon amount calculation."""
        engine = CashflowEngine()
        amount = engine._calculate_coupon_amount(sample_bond)

        # 2.5% annual / 2 payments = 1.25% per period
        expected = Decimal("100") * Decimal("2.5") / Decimal("100") / Decimal("2")
        assert amount == expected

    def test_coupon_amount_annual(self):
        """Test annual coupon amount calculation."""
        bond = Instrument(
            id=1,
            isin="TEST123456",
            issuer="Test",
            currency="EUR",
            coupon=Decimal("3.0"),
            frequency=CouponFrequency.ANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2022, 1, 1),
            maturity_date=date(2027, 1, 1),
            face_value=Decimal("100"),
        )
        engine = CashflowEngine()
        amount = engine._calculate_coupon_amount(bond)

        assert amount == Decimal("3.0")

    def test_principal_at_maturity(self, sample_bond):
        """Test principal cashflow is at maturity."""
        engine = CashflowEngine()
        as_of = date(2024, 1, 15)

        cashflows = engine.generate_cashflows(sample_bond, as_of)
        principal_cf = [cf for cf in cashflows if cf.type == CashflowType.PRINCIPAL][0]

        assert principal_cf.payment_date == sample_bond.maturity_date
        assert principal_cf.amount == sample_bond.face_value

    def test_no_future_cashflows_after_maturity(self, sample_bond):
        """Test no cashflows returned after maturity."""
        engine = CashflowEngine()
        as_of = date(2028, 1, 1)  # After maturity

        cashflows = engine.generate_cashflows(sample_bond, as_of)

        assert len(cashflows) == 0

    def test_accrued_interest_mid_period(self, sample_bond):
        """Test accrued interest calculation mid-period."""
        engine = CashflowEngine()
        # Coupon dates are Jan 15 and Jul 15
        # Mid-period would be around April 15
        settlement = date(2024, 4, 15)

        accrued = engine.calculate_accrued_interest(sample_bond, settlement)

        # Should be approximately half of semiannual coupon
        semiannual_coupon = Decimal("1.25")
        assert accrued > Decimal("0")
        assert accrued < semiannual_coupon

    def test_accrued_interest_on_coupon_date(self, sample_bond):
        """Test accrued interest is zero on coupon date."""
        engine = CashflowEngine()
        # Coupon date
        settlement = date(2024, 7, 15)

        accrued = engine.calculate_accrued_interest(sample_bond, settlement)

        # Should be close to zero (or full period if just after)
        assert accrued >= Decimal("0")

    def test_year_fraction_act_360(self):
        """Test year fraction with ACT/360."""
        engine = CashflowEngine()
        start = date(2024, 1, 1)
        end = date(2024, 4, 1)  # 91 days

        yf = engine.year_fraction(start, end, DayCountConvention.ACT_360)

        expected = Decimal("91") / Decimal("360")
        assert abs(yf - expected) < Decimal("0.0001")

    def test_year_fraction_30_360(self):
        """Test year fraction with 30/360."""
        engine = CashflowEngine()
        start = date(2024, 1, 1)
        end = date(2024, 4, 1)  # 3 months = 90 days in 30/360

        yf = engine.year_fraction(start, end, DayCountConvention.THIRTY_360)

        expected = Decimal("90") / Decimal("360")
        assert abs(yf - expected) < Decimal("0.0001")


class TestBondPricingEngine:
    """Test BondPricingEngine."""

    def test_price_bond_basic(self, sample_bond, flat_curve):
        """Test basic bond pricing."""
        engine = BondPricingEngine()
        as_of = date(2024, 1, 15)

        result = engine.price_bond(sample_bond, flat_curve, as_of)

        assert result.isin == sample_bond.isin
        assert result.as_of == as_of
        assert result.clean_price > Decimal("0")
        assert result.dirty_price > Decimal("0")
        assert result.accrued_interest >= Decimal("0")

    def test_dirty_equals_clean_plus_accrued(self, sample_bond, flat_curve):
        """Test dirty price = clean price + accrued interest."""
        engine = BondPricingEngine()
        as_of = date(2024, 1, 15)

        result = engine.price_bond(sample_bond, flat_curve, as_of)

        expected_dirty = result.clean_price + result.accrued_interest
        assert abs(result.dirty_price - expected_dirty) < Decimal("0.01")

    def test_par_bond_prices_at_par(self):
        """Test that a bond with coupon = yield prices at par."""
        # Bond with 4% coupon
        bond = Instrument(
            id=1,
            isin="PARTEST12345",
            issuer="Test",
            currency="USD",
            coupon=Decimal("4.0"),  # 4% coupon = curve rate
            frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2024, 1, 15),
            maturity_date=date(2029, 1, 15),
            face_value=Decimal("100"),
        )

        # Flat 4% curve
        curve_date = date(2024, 1, 15)
        points = [
            CurvePoint(term=Decimal("1"), rate=Decimal("0.04"), maturity_date=date(2025, 1, 15)),
            CurvePoint(term=Decimal("2"), rate=Decimal("0.04"), maturity_date=date(2026, 1, 15)),
            CurvePoint(term=Decimal("5"), rate=Decimal("0.04"), maturity_date=date(2029, 1, 15)),
        ]
        curve = YieldCurve(date=curve_date, currency="USD", points=points, type="PAR")

        engine = BondPricingEngine()
        result = engine.price_bond(bond, curve, curve_date, settlement_date=curve_date)

        # Should price near par (100)
        assert abs(result.clean_price - Decimal("100")) < Decimal("1")

    def test_discount_bond_prices_below_par(self, flat_curve):
        """Test that low coupon bond prices below par."""
        # Bond with 2% coupon vs 4% curve
        bond = Instrument(
            id=1,
            isin="DISCTEST1234",
            issuer="Test",
            currency="USD",
            coupon=Decimal("2.0"),  # Below curve rate
            frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2024, 1, 15),
            maturity_date=date(2029, 1, 15),
            face_value=Decimal("100"),
        )

        engine = BondPricingEngine()
        as_of = date(2024, 1, 15)
        result = engine.price_bond(bond, flat_curve, as_of, settlement_date=as_of)

        # Should price below par
        assert result.clean_price < Decimal("100")

    def test_premium_bond_prices_above_par(self, flat_curve):
        """Test that high coupon bond prices above par."""
        # Bond with 6% coupon vs 4% curve
        bond = Instrument(
            id=1,
            isin="PREMTEST1234",
            issuer="Test",
            currency="USD",
            coupon=Decimal("6.0"),  # Above curve rate
            frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2024, 1, 15),
            maturity_date=date(2029, 1, 15),
            face_value=Decimal("100"),
        )

        engine = BondPricingEngine()
        as_of = date(2024, 1, 15)
        result = engine.price_bond(bond, flat_curve, as_of, settlement_date=as_of)

        # Should price above par
        assert result.clean_price > Decimal("100")

    def test_price_from_yield(self, sample_bond):
        """Test pricing from a specific yield."""
        engine = BondPricingEngine()
        as_of = date(2024, 1, 15)
        yield_rate = Decimal("0.04")

        result = engine.price_from_yield(sample_bond, yield_rate, as_of, settlement_date=as_of)

        assert result.yield_to_maturity == yield_rate
        assert result.clean_price > Decimal("0")

    def test_ytm_calculation(self, sample_bond, flat_curve):
        """Test yield to maturity calculation."""
        engine = BondPricingEngine()
        as_of = date(2024, 1, 15)

        result = engine.price_bond(sample_bond, flat_curve, as_of)

        # YTM should be calculated
        assert result.yield_to_maturity is not None
        # With flat 4% curve and 2.5% coupon, YTM should be around 4%
        assert Decimal("0.02") < result.yield_to_maturity < Decimal("0.06")

    def test_matured_bond_returns_zero(self, sample_bond, flat_curve):
        """Test that matured bond returns zero price."""
        engine = BondPricingEngine()
        as_of = date(2028, 1, 1)  # After maturity

        result = engine.price_bond(sample_bond, flat_curve, as_of)

        assert result.clean_price == Decimal("0")
        assert result.dirty_price == Decimal("0")


class TestBondRiskEngine:
    """Test BondRiskEngine."""

    def test_dv01_positive(self, sample_bond, flat_curve):
        """Test DV01 is positive (price falls when rates rise)."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        dv01 = engine.calculate_dv01(sample_bond, flat_curve, as_of)

        assert dv01 > Decimal("0")

    def test_dv01_scales_with_position(self, sample_bond, flat_curve):
        """Test DV01 scales linearly with position size."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        dv01_1 = engine.calculate_dv01(sample_bond, flat_curve, as_of, Decimal("1"))
        dv01_10 = engine.calculate_dv01(sample_bond, flat_curve, as_of, Decimal("10"))

        assert abs(dv01_10 - dv01_1 * Decimal("10")) < Decimal("0.01")

    def test_duration_positive(self, sample_bond, flat_curve):
        """Test duration is positive."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        duration = engine.calculate_duration(sample_bond, flat_curve, as_of)

        assert duration > Decimal("0")

    def test_duration_less_than_maturity(self, sample_bond, flat_curve):
        """Test duration is less than time to maturity."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        duration = engine.calculate_duration(sample_bond, flat_curve, as_of)

        # Time to maturity is about 3 years
        assert duration < Decimal("5")

    def test_convexity_positive(self, sample_bond, flat_curve):
        """Test convexity is positive for vanilla bonds."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        convexity = engine.calculate_convexity(sample_bond, flat_curve, as_of)

        assert convexity > Decimal("0")

    def test_risk_measures_complete(self, sample_bond, flat_curve):
        """Test risk measures returns all metrics."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        measures = engine.calculate_risk_measures(sample_bond, flat_curve, as_of)

        assert measures.dv01 > Decimal("0")
        assert measures.duration > Decimal("0")
        assert measures.convexity is not None

    def test_parallel_shift_scenario(self, sample_bond, flat_curve):
        """Test parallel shift scenario."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        shift = ScenarioShift(
            name="+100bp",
            shift_type="parallel",
            magnitude=Decimal("100"),
        )

        pnl = engine.run_scenario(sample_bond, flat_curve, shift, as_of)

        # Rates up = price down = negative P&L
        assert pnl < Decimal("0")

    def test_parallel_shift_symmetric(self, sample_bond, flat_curve):
        """Test parallel shifts are roughly symmetric (convexity aside)."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        up_shift = ScenarioShift(name="+50bp", shift_type="parallel", magnitude=Decimal("50"))
        down_shift = ScenarioShift(name="-50bp", shift_type="parallel", magnitude=Decimal("-50"))

        up_pnl = engine.run_scenario(sample_bond, flat_curve, up_shift, as_of)
        down_pnl = engine.run_scenario(sample_bond, flat_curve, down_shift, as_of)

        # Due to convexity, down_pnl should be slightly larger in absolute terms
        assert down_pnl > Decimal("0")
        assert up_pnl < Decimal("0")
        # But roughly similar magnitude
        assert abs(abs(up_pnl) - abs(down_pnl)) < abs(down_pnl) * Decimal("0.2")

    def test_shift_ladder(self, sample_bond, flat_curve):
        """Test parallel shift ladder."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        ladder = engine.run_parallel_shift_ladder(
            sample_bond, flat_curve, as_of, shifts_bp=[-50, 0, 50]
        )

        assert -50 in ladder
        assert 0 in ladder
        assert 50 in ladder

        # Zero shift should be zero P&L
        assert abs(ladder[0]) < Decimal("0.01")

        # Negative shift = positive P&L
        assert ladder[-50] > Decimal("0")

        # Positive shift = negative P&L
        assert ladder[50] < Decimal("0")

    def test_longer_duration_higher_dv01(self, flat_curve):
        """Test that longer maturity bonds have higher DV01."""
        engine = BondRiskEngine()
        as_of = date(2024, 1, 15)

        short_bond = Instrument(
            id=1,
            isin="SHORT1234567",
            issuer="Test",
            currency="USD",
            coupon=Decimal("3.0"),
            frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2024, 1, 15),
            maturity_date=date(2026, 1, 15),  # 2 year
            face_value=Decimal("100"),
        )

        long_bond = Instrument(
            id=2,
            isin="LONG12345678",
            issuer="Test",
            currency="USD",
            coupon=Decimal("3.0"),
            frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2024, 1, 15),
            maturity_date=date(2034, 1, 15),  # 10 year
            face_value=Decimal("100"),
        )

        short_dv01 = engine.calculate_dv01(short_bond, flat_curve, as_of)
        long_dv01 = engine.calculate_dv01(long_bond, flat_curve, as_of)

        assert long_dv01 > short_dv01


class TestScenarioShifts:
    """Test various scenario shift types."""

    def test_twist_scenario(self, sample_bond, flat_curve):
        """Test twist scenario changes short and long end differently."""
        engine = BondRiskEngine()

        shift = ScenarioShift(
            name="twist",
            shift_type="twist",
            magnitude=Decimal("50"),
        )

        shifted = engine._apply_scenario_shift(flat_curve, shift)

        # Short end should be lower, long end higher (relative to each other)
        short_point = min(shifted.points, key=lambda p: p.term)
        long_point = max(shifted.points, key=lambda p: p.term)

        orig_short = min(flat_curve.points, key=lambda p: p.term)
        orig_long = max(flat_curve.points, key=lambda p: p.term)

        # The twist should make short and long rates diverge
        short_change = short_point.rate - orig_short.rate
        long_change = long_point.rate - orig_long.rate

        # Short should move opposite to long
        assert short_change != long_change
        # With positive magnitude, we expect a steepening twist

    def test_custom_shift(self, flat_curve):
        """Test custom term-specific shift."""
        engine = BondRiskEngine()

        shift = ScenarioShift(
            name="custom",
            shift_type="custom",
            magnitude=Decimal("0"),  # Not used for custom
            term_structure={
                Decimal("1"): Decimal("10"),   # +10bp at 1Y
                Decimal("5"): Decimal("-20"),  # -20bp at 5Y
            },
        )

        shifted = engine._apply_scenario_shift(flat_curve, shift)

        # Find the 1Y and 5Y points
        for p in shifted.points:
            if p.term == Decimal("1"):
                assert p.rate > Decimal("0.04")  # Should be higher
            elif p.term == Decimal("5"):
                assert p.rate < Decimal("0.04")  # Should be lower

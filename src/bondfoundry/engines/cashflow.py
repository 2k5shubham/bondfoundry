"""Cashflow generation engine for fixed-income instruments."""

from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Tuple

from dateutil.relativedelta import relativedelta

from ..domain.entities import Cashflow, CashflowType
from ..models.instrument import CouponFrequency, DayCountConvention, Instrument


class CashflowEngine:
    """Engine for generating bond cashflows.

    Generates coupon and principal cashflows based on instrument
    characteristics including frequency, day count convention, and dates.
    """

    # Coupon frequency to months mapping
    FREQUENCY_MONTHS = {
        CouponFrequency.ANNUAL: 12,
        CouponFrequency.SEMIANNUAL: 6,
        CouponFrequency.QUARTERLY: 3,
        CouponFrequency.MONTHLY: 1,
    }

    def generate_cashflows(
        self,
        instrument: Instrument,
        as_of: date,
    ) -> List[Cashflow]:
        """Generate all future cashflows for an instrument.

        Args:
            instrument: Bond instrument
            as_of: Valuation date (only cashflows after this date returned)

        Returns:
            List of future cashflows (coupons + principal)
        """
        cashflows: List[Cashflow] = []

        # Generate coupon cashflows
        coupon_dates = self._generate_coupon_dates(instrument)
        coupon_amount = self._calculate_coupon_amount(instrument)

        for payment_date in coupon_dates:
            if payment_date > as_of:
                cashflows.append(
                    Cashflow(
                        payment_date=payment_date,
                        amount=coupon_amount,
                        type=CashflowType.COUPON,
                    )
                )

        # Add principal at maturity
        if instrument.maturity_date > as_of:
            cashflows.append(
                Cashflow(
                    payment_date=instrument.maturity_date,
                    amount=instrument.face_value,
                    type=CashflowType.PRINCIPAL,
                )
            )

        # Sort by payment date
        return sorted(cashflows, key=lambda cf: cf.payment_date)

    def calculate_accrued_interest(
        self,
        instrument: Instrument,
        settlement_date: date,
    ) -> Decimal:
        """Calculate accrued interest as of settlement date.

        Args:
            instrument: Bond instrument
            settlement_date: Settlement date for accrual calculation

        Returns:
            Accrued interest amount per face value unit
        """
        if settlement_date <= instrument.issue_date:
            return Decimal("0")

        if settlement_date >= instrument.maturity_date:
            return Decimal("0")

        # Find the previous and next coupon dates
        prev_coupon, next_coupon = self._find_surrounding_coupon_dates(
            instrument, settlement_date
        )

        # Calculate day count fraction
        accrual_days = self._day_count(
            prev_coupon, settlement_date, instrument.day_count
        )
        period_days = self._day_count(
            prev_coupon, next_coupon, instrument.day_count
        )

        if period_days == 0:
            return Decimal("0")

        # Accrued = coupon * (days accrued / days in period)
        coupon_amount = self._calculate_coupon_amount(instrument)
        accrued = coupon_amount * Decimal(accrual_days) / Decimal(period_days)

        return accrued.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def _generate_coupon_dates(self, instrument: Instrument) -> List[date]:
        """Generate all coupon payment dates from issue to maturity.

        Args:
            instrument: Bond instrument

        Returns:
            List of coupon payment dates
        """
        dates: List[date] = []
        months = self.FREQUENCY_MONTHS.get(instrument.frequency, 12)

        # Start from maturity and work backwards
        current = instrument.maturity_date
        while current > instrument.issue_date:
            dates.append(current)
            current = current - relativedelta(months=months)

        return sorted(dates)

    def _calculate_coupon_amount(self, instrument: Instrument) -> Decimal:
        """Calculate periodic coupon payment amount.

        Args:
            instrument: Bond instrument

        Returns:
            Coupon amount per period
        """
        # Annual coupon rate / number of payments per year
        payments_per_year = Decimal(12 // self.FREQUENCY_MONTHS.get(
            instrument.frequency, 12
        ))
        annual_coupon = instrument.face_value * instrument.coupon / Decimal("100")
        return (annual_coupon / payments_per_year).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

    def _find_surrounding_coupon_dates(
        self,
        instrument: Instrument,
        target_date: date,
    ) -> Tuple[date, date]:
        """Find the coupon dates before and after target date.

        Args:
            instrument: Bond instrument
            target_date: Date to find surrounding coupons for

        Returns:
            Tuple of (previous_coupon_date, next_coupon_date)
        """
        coupon_dates = self._generate_coupon_dates(instrument)

        # Add issue date as a reference point for first period
        all_dates = [instrument.issue_date] + coupon_dates

        prev_date = instrument.issue_date
        next_date = instrument.maturity_date

        for i, d in enumerate(all_dates):
            if d <= target_date:
                prev_date = d
            if d > target_date:
                next_date = d
                break

        return prev_date, next_date

    def _day_count(
        self,
        start_date: date,
        end_date: date,
        convention: DayCountConvention,
    ) -> int:
        """Calculate day count between two dates using specified convention.

        Args:
            start_date: Start of period
            end_date: End of period
            convention: Day count convention

        Returns:
            Number of days per convention
        """
        if convention == DayCountConvention.ACT_ACT:
            return (end_date - start_date).days

        elif convention == DayCountConvention.ACT_360:
            return (end_date - start_date).days

        elif convention == DayCountConvention.ACT_365:
            return (end_date - start_date).days

        elif convention in (DayCountConvention.THIRTY_360, DayCountConvention.THIRTY_E_360):
            # 30/360 conventions
            d1 = min(start_date.day, 30)
            d2 = min(end_date.day, 30) if d1 == 30 else end_date.day

            if convention == DayCountConvention.THIRTY_E_360:
                d1 = min(start_date.day, 30)
                d2 = min(end_date.day, 30)

            return (
                360 * (end_date.year - start_date.year)
                + 30 * (end_date.month - start_date.month)
                + (d2 - d1)
            )

        else:
            # Default to actual days
            return (end_date - start_date).days

    def year_fraction(
        self,
        start_date: date,
        end_date: date,
        convention: DayCountConvention,
    ) -> Decimal:
        """Calculate year fraction between two dates.

        Args:
            start_date: Start of period
            end_date: End of period
            convention: Day count convention

        Returns:
            Fraction of year as Decimal
        """
        days = self._day_count(start_date, end_date, convention)

        if convention == DayCountConvention.ACT_ACT:
            # Use actual days in year
            year_days = 366 if self._is_leap_year(end_date.year) else 365
            return Decimal(days) / Decimal(year_days)

        elif convention == DayCountConvention.ACT_360:
            return Decimal(days) / Decimal(360)

        elif convention == DayCountConvention.ACT_365:
            return Decimal(days) / Decimal(365)

        elif convention in (DayCountConvention.THIRTY_360, DayCountConvention.THIRTY_E_360):
            return Decimal(days) / Decimal(360)

        else:
            return Decimal(days) / Decimal(365)

    @staticmethod
    def _is_leap_year(year: int) -> bool:
        """Check if year is a leap year."""
        return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)

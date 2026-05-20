"""Curve provider implementations."""

import csv
import logging
from abc import ABC, abstractmethod
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from ..domain.entities import CurvePoint, YieldCurve
from ..models.curve import CurveSource, CurveType

logger = logging.getLogger(__name__)


class BaseCurveProvider(ABC):
    """Base class for curve providers."""

    source: CurveSource
    default_currency: str = "EUR"

    @abstractmethod
    async def get_curve(self, curve_date: date, currency: str) -> Optional[YieldCurve]:
        """Fetch yield curve for a specific date and currency."""
        ...

    @abstractmethod
    async def get_latest_curve(self, currency: str) -> Optional[YieldCurve]:
        """Fetch the latest available curve for a currency."""
        ...

    def _create_yield_curve(
        self,
        curve_date: date,
        currency: str,
        points: List[CurvePoint],
        curve_type: str = "PAR",
    ) -> YieldCurve:
        """Create a YieldCurve from points."""
        return YieldCurve(
            date=curve_date,
            currency=currency,
            points=points,
            type=curve_type,  # type: ignore[arg-type]
        )


class ECBCurveProvider(BaseCurveProvider):
    """European Central Bank yield curve provider.

    Fetches AAA-rated Euro area government bond yield curves from the ECB
    Statistical Data Warehouse (SDW) API.

    Reference: https://data.ecb.europa.eu/
    """

    source = CurveSource.ECB
    default_currency = "EUR"

    # ECB SDW API endpoint
    BASE_URL = "https://data-api.ecb.europa.eu/service/data"
    DATASET = "YC"  # Yield Curve dataset

    # Standard ECB tenors (in months)
    TENORS = {
        "3M": Decimal("0.25"),
        "6M": Decimal("0.5"),
        "1Y": Decimal("1"),
        "2Y": Decimal("2"),
        "3Y": Decimal("3"),
        "5Y": Decimal("5"),
        "7Y": Decimal("7"),
        "10Y": Decimal("10"),
        "15Y": Decimal("15"),
        "20Y": Decimal("20"),
        "30Y": Decimal("30"),
    }

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url or self.BASE_URL
        self.timeout = timeout

    async def get_curve(self, curve_date: date, currency: str) -> Optional[YieldCurve]:
        """Fetch yield curve from ECB for a specific date."""
        if currency != "EUR":
            logger.warning(f"ECB provider only supports EUR, requested: {currency}")
            return None

        try:
            points = await self._fetch_ecb_curve(curve_date)
            if not points:
                return None

            return self._create_yield_curve(curve_date, currency, points, "PAR")

        except Exception as e:
            logger.error(f"Error fetching ECB curve for {curve_date}: {e}")
            return None

    async def get_latest_curve(self, currency: str) -> Optional[YieldCurve]:
        """Fetch the latest available ECB curve."""
        if currency != "EUR":
            logger.warning(f"ECB provider only supports EUR, requested: {currency}")
            return None

        # Try today and the last 5 business days
        check_date = date.today()
        for _ in range(7):
            curve = await self.get_curve(check_date, currency)
            if curve:
                return curve
            check_date -= timedelta(days=1)

        return None

    async def _fetch_ecb_curve(self, curve_date: date) -> List[CurvePoint]:
        """Fetch curve data from ECB API."""
        points: List[CurvePoint] = []

        # ECB SDW key format: YC.B.U2.EUR.4F.G_N_A.SV_C_YM.{TENOR}
        # B = Business, U2 = Euro Area, EUR = Currency
        # 4F = Daily, G_N_A = Government bonds (AAA-rated)
        # SV_C_YM = Spot rate, Continuously compounded, Yield to Maturity

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for tenor_name, tenor_years in self.TENORS.items():
                try:
                    key = f"B.U2.EUR.4F.G_N_A.SV_C_YM.{tenor_name}"
                    url = f"{self.base_url}/{self.DATASET}/{key}"

                    params = {
                        "startPeriod": curve_date.isoformat(),
                        "endPeriod": curve_date.isoformat(),
                        "format": "jsondata",
                    }

                    response = await client.get(url, params=params)

                    if response.status_code == 200:
                        data = response.json()
                        rate = self._parse_ecb_response(data)
                        if rate is not None:
                            maturity_date = curve_date + timedelta(
                                days=int(float(tenor_years) * 365)
                            )
                            points.append(
                                CurvePoint(
                                    term=tenor_years,
                                    rate=rate / Decimal("100"),  # Convert from % to decimal
                                    maturity_date=maturity_date,
                                )
                            )
                    else:
                        logger.debug(
                            f"No data for tenor {tenor_name} on {curve_date}: {response.status_code}"
                        )

                except Exception as e:
                    logger.warning(f"Error fetching tenor {tenor_name}: {e}")
                    continue

        return points

    def _parse_ecb_response(self, data: Dict[str, Any]) -> Optional[Decimal]:
        """Parse ECB JSON response to extract rate value."""
        try:
            # Navigate ECB JSON structure
            datasets = data.get("dataSets", [])
            if not datasets:
                return None

            series = datasets[0].get("series", {})
            if not series:
                return None

            # Get first series
            first_series = next(iter(series.values()), {})
            observations = first_series.get("observations", {})

            if observations:
                # Get the first observation value
                first_obs = next(iter(observations.values()), [])
                if first_obs:
                    return Decimal(str(first_obs[0]))

        except (KeyError, IndexError, TypeError) as e:
            logger.debug(f"Error parsing ECB response: {e}")

        return None


class StaticCSVCurveProvider(BaseCurveProvider):
    """Curve provider that loads curves from CSV files.

    Expected CSV format:
    date,currency,term,rate,maturity_date
    2024-01-15,EUR,1,0.035,2025-01-15
    2024-01-15,EUR,2,0.038,2026-01-15
    ...
    """

    source = CurveSource.STATIC_CSV

    def __init__(self, csv_path: Path) -> None:
        self.csv_path = csv_path
        self._curves: Dict[str, Dict[str, YieldCurve]] = {}  # currency -> date_str -> curve
        self._loaded = False

    async def get_curve(self, curve_date: date, currency: str) -> Optional[YieldCurve]:
        """Get curve from loaded CSV data."""
        if not self._loaded:
            await self._load_csv()

        date_str = curve_date.isoformat()
        return self._curves.get(currency, {}).get(date_str)

    async def get_latest_curve(self, currency: str) -> Optional[YieldCurve]:
        """Get the most recent curve for a currency."""
        if not self._loaded:
            await self._load_csv()

        currency_curves = self._curves.get(currency, {})
        if not currency_curves:
            return None

        # Return the curve with the latest date
        latest_date = max(currency_curves.keys())
        return currency_curves[latest_date]

    async def _load_csv(self) -> None:
        """Load curves from CSV file."""
        if not self.csv_path.exists():
            logger.warning(f"CSV file not found: {self.csv_path}")
            self._loaded = True
            return

        points_by_curve: Dict[str, Dict[str, List[CurvePoint]]] = {}

        try:
            with open(self.csv_path, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    currency = row["currency"]
                    date_str = row["date"]

                    if currency not in points_by_curve:
                        points_by_curve[currency] = {}
                    if date_str not in points_by_curve[currency]:
                        points_by_curve[currency][date_str] = []

                    point = CurvePoint(
                        term=Decimal(row["term"]),
                        rate=Decimal(row["rate"]),
                        maturity_date=date.fromisoformat(row["maturity_date"]),
                    )
                    points_by_curve[currency][date_str].append(point)

            # Convert to YieldCurve objects
            for currency, dates in points_by_curve.items():
                self._curves[currency] = {}
                for date_str, points in dates.items():
                    self._curves[currency][date_str] = self._create_yield_curve(
                        curve_date=date.fromisoformat(date_str),
                        currency=currency,
                        points=sorted(points, key=lambda p: p.term),
                        curve_type="PAR",
                    )

            logger.info(
                f"Loaded {sum(len(d) for d in self._curves.values())} curves from {self.csv_path}"
            )

        except Exception as e:
            logger.error(f"Error loading CSV curves: {e}")

        self._loaded = True


class MockCurveProvider(BaseCurveProvider):
    """Mock curve provider for testing and development.

    Generates synthetic yield curves with configurable parameters.
    """

    source = CurveSource.MOCK

    # Default curve shape parameters (upward sloping)
    DEFAULT_BASE_RATE = Decimal("0.03")  # 3%
    DEFAULT_SLOPE = Decimal("0.002")  # 20bp per year
    DEFAULT_TENORS = [
        Decimal("0.25"),
        Decimal("0.5"),
        Decimal("1"),
        Decimal("2"),
        Decimal("3"),
        Decimal("5"),
        Decimal("7"),
        Decimal("10"),
        Decimal("15"),
        Decimal("20"),
        Decimal("30"),
    ]

    def __init__(
        self,
        base_rate: Optional[Decimal] = None,
        slope: Optional[Decimal] = None,
        tenors: Optional[List[Decimal]] = None,
    ) -> None:
        self.base_rate = base_rate or self.DEFAULT_BASE_RATE
        self.slope = slope or self.DEFAULT_SLOPE
        self.tenors = tenors or self.DEFAULT_TENORS

    async def get_curve(self, curve_date: date, currency: str) -> Optional[YieldCurve]:
        """Generate a mock yield curve for any date/currency."""
        points = self._generate_curve_points(curve_date)
        return self._create_yield_curve(curve_date, currency, points, "PAR")

    async def get_latest_curve(self, currency: str) -> Optional[YieldCurve]:
        """Generate a mock curve for today."""
        return await self.get_curve(date.today(), currency)

    def _generate_curve_points(self, curve_date: date) -> List[CurvePoint]:
        """Generate synthetic curve points with upward slope."""
        points: List[CurvePoint] = []

        for tenor in self.tenors:
            # Simple linear slope: rate = base + slope * term
            rate = self.base_rate + self.slope * tenor

            # Add small term premium for longer maturities
            if tenor > Decimal("10"):
                rate += Decimal("0.001") * (tenor - Decimal("10"))

            maturity_date = curve_date + timedelta(days=int(float(tenor) * 365))

            points.append(
                CurvePoint(
                    term=tenor,
                    rate=rate,
                    maturity_date=maturity_date,
                )
            )

        return points

    def with_parallel_shift(self, shift_bps: Decimal) -> "MockCurveProvider":
        """Create a new provider with a parallel shift applied."""
        shift_decimal = shift_bps / Decimal("10000")
        return MockCurveProvider(
            base_rate=self.base_rate + shift_decimal,
            slope=self.slope,
            tenors=self.tenors,
        )

    def with_steepening(self, additional_slope: Decimal) -> "MockCurveProvider":
        """Create a new provider with steeper curve."""
        return MockCurveProvider(
            base_rate=self.base_rate,
            slope=self.slope + additional_slope,
            tenors=self.tenors,
        )

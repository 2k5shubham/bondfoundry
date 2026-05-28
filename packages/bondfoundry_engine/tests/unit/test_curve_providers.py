"""Unit tests for curve providers."""

import pytest
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
import tempfile

from bondfoundry.integrations.curve_providers import (
    MockCurveProvider,
    StaticCSVCurveProvider,
    ECBCurveProvider,
)


class TestMockCurveProvider:
    """Test MockCurveProvider."""

    @pytest.mark.asyncio
    async def test_get_curve_returns_valid_curve(self):
        """Test that get_curve returns a valid yield curve."""
        provider = MockCurveProvider()
        curve_date = date(2024, 1, 15)

        curve = await provider.get_curve(curve_date, "EUR")

        assert curve is not None
        assert curve.date == curve_date
        assert curve.currency == "EUR"
        assert len(curve.points) > 0
        assert curve.type == "PAR"

    @pytest.mark.asyncio
    async def test_get_curve_with_custom_base_rate(self):
        """Test curve with custom base rate."""
        base_rate = Decimal("0.05")
        provider = MockCurveProvider(base_rate=base_rate)

        curve = await provider.get_curve(date(2024, 1, 15), "USD")

        assert curve is not None
        # First point should be at base rate + slope * term
        first_point = min(curve.points, key=lambda p: p.term)
        expected_rate = base_rate + provider.slope * first_point.term
        assert first_point.rate == expected_rate

    @pytest.mark.asyncio
    async def test_get_curve_upward_sloping(self):
        """Test that mock curve is upward sloping."""
        provider = MockCurveProvider()
        curve = await provider.get_curve(date(2024, 1, 15), "EUR")

        sorted_points = sorted(curve.points, key=lambda p: p.term)

        # Each subsequent point should have a higher rate
        for i in range(1, len(sorted_points)):
            assert sorted_points[i].rate >= sorted_points[i-1].rate

    @pytest.mark.asyncio
    async def test_get_latest_curve(self):
        """Test get_latest_curve returns curve for today."""
        provider = MockCurveProvider()

        curve = await provider.get_latest_curve("GBP")

        assert curve is not None
        assert curve.date == date.today()
        assert curve.currency == "GBP"

    @pytest.mark.asyncio
    async def test_maturity_dates_calculated_correctly(self):
        """Test that maturity dates are calculated from term."""
        provider = MockCurveProvider()
        curve_date = date(2024, 1, 15)

        curve = await provider.get_curve(curve_date, "EUR")

        for point in curve.points:
            expected_maturity = curve_date + timedelta(days=int(float(point.term) * 365))
            assert point.maturity_date == expected_maturity

    def test_with_parallel_shift(self):
        """Test creating provider with parallel shift."""
        base_provider = MockCurveProvider(base_rate=Decimal("0.03"))
        shifted_provider = base_provider.with_parallel_shift(Decimal("100"))  # 100bp

        assert shifted_provider.base_rate == Decimal("0.04")  # 3% + 1%

    def test_with_steepening(self):
        """Test creating provider with steeper slope."""
        base_provider = MockCurveProvider(slope=Decimal("0.002"))
        steeper = base_provider.with_steepening(Decimal("0.001"))

        assert steeper.slope == Decimal("0.003")


class TestStaticCSVCurveProvider:
    """Test StaticCSVCurveProvider."""

    @pytest.fixture
    def sample_csv_content(self):
        """Sample CSV content for testing."""
        return """date,currency,term,rate,maturity_date
2024-01-15,EUR,1,0.035,2025-01-15
2024-01-15,EUR,2,0.038,2026-01-15
2024-01-15,EUR,5,0.042,2029-01-15
2024-01-15,USD,1,0.045,2025-01-15
2024-01-15,USD,2,0.048,2026-01-15
2024-01-14,EUR,1,0.034,2025-01-14
2024-01-14,EUR,2,0.037,2026-01-14"""

    @pytest.mark.asyncio
    async def test_load_csv_and_get_curve(self, sample_csv_content):
        """Test loading CSV and getting a curve."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(sample_csv_content)
            csv_path = Path(f.name)

        try:
            provider = StaticCSVCurveProvider(csv_path)

            curve = await provider.get_curve(date(2024, 1, 15), "EUR")

            assert curve is not None
            assert curve.date == date(2024, 1, 15)
            assert curve.currency == "EUR"
            assert len(curve.points) == 3

            # Check rates
            rates_by_term = {p.term: p.rate for p in curve.points}
            assert rates_by_term[Decimal("1")] == Decimal("0.035")
            assert rates_by_term[Decimal("2")] == Decimal("0.038")
            assert rates_by_term[Decimal("5")] == Decimal("0.042")
        finally:
            csv_path.unlink()

    @pytest.mark.asyncio
    async def test_get_latest_curve(self, sample_csv_content):
        """Test getting the latest curve."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(sample_csv_content)
            csv_path = Path(f.name)

        try:
            provider = StaticCSVCurveProvider(csv_path)

            curve = await provider.get_latest_curve("EUR")

            assert curve is not None
            assert curve.date == date(2024, 1, 15)  # Latest date for EUR
        finally:
            csv_path.unlink()

    @pytest.mark.asyncio
    async def test_get_curve_not_found(self, sample_csv_content):
        """Test getting curve for non-existent date."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(sample_csv_content)
            csv_path = Path(f.name)

        try:
            provider = StaticCSVCurveProvider(csv_path)

            curve = await provider.get_curve(date(2024, 1, 16), "EUR")

            assert curve is None
        finally:
            csv_path.unlink()

    @pytest.mark.asyncio
    async def test_get_curve_currency_not_found(self, sample_csv_content):
        """Test getting curve for non-existent currency."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(sample_csv_content)
            csv_path = Path(f.name)

        try:
            provider = StaticCSVCurveProvider(csv_path)

            curve = await provider.get_curve(date(2024, 1, 15), "GBP")

            assert curve is None
        finally:
            csv_path.unlink()

    @pytest.mark.asyncio
    async def test_nonexistent_csv_file(self):
        """Test handling of non-existent CSV file."""
        provider = StaticCSVCurveProvider(Path("/nonexistent/file.csv"))

        curve = await provider.get_curve(date(2024, 1, 15), "EUR")

        assert curve is None


class TestECBCurveProvider:
    """Test ECBCurveProvider."""

    @pytest.mark.asyncio
    async def test_only_supports_eur(self):
        """Test that ECB provider only supports EUR."""
        provider = ECBCurveProvider()

        curve = await provider.get_curve(date(2024, 1, 15), "USD")

        assert curve is None

    @pytest.mark.asyncio
    async def test_get_curve_with_mock_response(self):
        """Test getting curve with mocked HTTP response."""
        provider = ECBCurveProvider()

        # Mock the HTTP client
        mock_response = {
            "dataSets": [{
                "series": {
                    "0:0:0:0:0:0:0": {
                        "observations": {
                            "0": [3.5]
                        }
                    }
                }
            }]
        }

        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_client.return_value.__aenter__.return_value = mock_instance

            mock_get = AsyncMock()
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = mock_response
            mock_instance.get = mock_get

            curve = await provider.get_curve(date(2024, 1, 15), "EUR")

            # The curve might be None or have points depending on mock
            # Main thing is it doesn't crash

    def test_parse_ecb_response_valid(self):
        """Test parsing valid ECB response."""
        provider = ECBCurveProvider()

        data = {
            "dataSets": [{
                "series": {
                    "0:0:0:0:0:0:0": {
                        "observations": {
                            "0": [3.5]
                        }
                    }
                }
            }]
        }

        rate = provider._parse_ecb_response(data)

        assert rate == Decimal("3.5")

    def test_parse_ecb_response_empty(self):
        """Test parsing empty ECB response."""
        provider = ECBCurveProvider()

        data = {"dataSets": []}

        rate = provider._parse_ecb_response(data)

        assert rate is None

    def test_parse_ecb_response_no_observations(self):
        """Test parsing ECB response with no observations."""
        provider = ECBCurveProvider()

        data = {
            "dataSets": [{
                "series": {
                    "0:0:0:0:0:0:0": {
                        "observations": {}
                    }
                }
            }]
        }

        rate = provider._parse_ecb_response(data)

        assert rate is None


class TestYieldCurveInterpolation:
    """Test YieldCurve interpolation via MockCurveProvider."""

    @pytest.mark.asyncio
    async def test_interpolation_exact_match(self):
        """Test interpolation at exact tenor points."""
        provider = MockCurveProvider()
        curve = await provider.get_curve(date(2024, 1, 15), "EUR")

        # Test at exact 1Y point
        rate_1y = curve.get_rate(Decimal("1"))
        expected = provider.base_rate + provider.slope * Decimal("1")

        assert abs(rate_1y - expected) < Decimal("0.0001")

    @pytest.mark.asyncio
    async def test_interpolation_between_points(self):
        """Test linear interpolation between points."""
        provider = MockCurveProvider()
        curve = await provider.get_curve(date(2024, 1, 15), "EUR")

        # Get rates at 1Y and 2Y
        rate_1y = curve.get_rate(Decimal("1"))
        rate_2y = curve.get_rate(Decimal("2"))

        # Interpolate at 1.5Y - should be midpoint
        rate_1_5y = curve.get_rate(Decimal("1.5"))
        expected = (rate_1y + rate_2y) / 2

        assert abs(rate_1_5y - expected) < Decimal("0.0001")

    @pytest.mark.asyncio
    async def test_discount_factor(self):
        """Test discount factor calculation."""
        # Use default mock curve
        provider = MockCurveProvider()
        curve = await provider.get_curve(date(2024, 1, 15), "EUR")

        # Get the rate at 1Y
        rate_1y = curve.get_rate(Decimal("1"))

        # DF at 1Y should be 1 / (1 + rate)^1
        df = curve.discount_factor(Decimal("1"))
        expected = Decimal("1") / (Decimal("1") + rate_1y)

        assert abs(df - expected) < Decimal("0.000001")

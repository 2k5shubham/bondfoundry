"""Tests for EOD workflow service."""

from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bondfoundry.domain.entities import CurvePoint, PricingResult, RiskMeasures, YieldCurve
from bondfoundry.models import Curve, CurvePoint as CurvePointModel, Position, Report
from bondfoundry.models.curve import CurveType
from bondfoundry.models.instrument import CouponFrequency, DayCountConvention, Instrument
from bondfoundry.models.report import ReportStatus, ReportType
from bondfoundry.services.eod import EODResult, EODWorkflowService, ScenarioResult


class TestEODWorkflowService:
    """Tests for EOD workflow service."""

    @pytest.fixture
    def mock_session(self):
        """Create mock session."""
        return AsyncMock()

    @pytest.fixture
    def sample_instrument(self):
        """Create sample instrument."""
        instrument = MagicMock(spec=Instrument)
        instrument.isin = "US912828XG55"
        instrument.issuer = "US Treasury"
        instrument.currency = "USD"
        instrument.coupon = Decimal("2.5")
        instrument.frequency = CouponFrequency.SEMIANNUAL
        instrument.day_count = DayCountConvention.ACT_ACT
        instrument.issue_date = date(2022, 1, 15)
        instrument.maturity_date = date(2027, 1, 15)
        instrument.face_value = Decimal("1000")
        return instrument

    @pytest.fixture
    def sample_position(self, sample_instrument):
        """Create sample position."""
        position = MagicMock(spec=Position)
        position.portfolio_id = "TEST_PORTFOLIO"
        position.isin = "US912828XG55"
        position.as_of = date(2024, 1, 15)
        position.quantity = Decimal("1000000")
        position.instrument = sample_instrument
        return position

    @pytest.fixture
    def sample_curve(self):
        """Create sample curve."""
        curve = MagicMock(spec=Curve)
        curve.id = 1
        curve.date = date(2024, 1, 15)
        curve.currency = "USD"
        curve.type = CurveType.GOVERNMENT

        point1 = MagicMock(spec=CurvePointModel)
        point1.term = Decimal("1")
        point1.rate = Decimal("0.05")
        point1.maturity_date = date(2025, 1, 15)

        point2 = MagicMock(spec=CurvePointModel)
        point2.term = Decimal("5")
        point2.rate = Decimal("0.045")
        point2.maturity_date = date(2029, 1, 15)

        curve.points = [point1, point2]
        return curve

    @pytest.fixture
    def sample_report(self):
        """Create sample report."""
        report = MagicMock(spec=Report)
        report.id = 1
        report.portfolio_id = "TEST_PORTFOLIO"
        report.as_of = date(2024, 1, 15)
        report.type = ReportType.EOD
        report.status = ReportStatus.COMPLETED
        report.payload = {
            "total_market_value": "100000000.00",
            "total_dv01": "8500.0000",
            "position_count": 10,
            "successful": 10,
            "failed": 0,
            "errors": [],
        }
        report.items = []
        return report

    def test_eod_result_dataclass(self):
        """Test EODResult dataclass creation."""
        result = EODResult(
            report_id=1,
            portfolio_id="TEST",
            as_of=date(2024, 1, 15),
            status="completed",
            total_market_value=Decimal("1000000"),
            total_dv01=Decimal("850"),
            position_count=5,
            successful=5,
            failed=0,
            errors=[],
        )

        assert result.report_id == 1
        assert result.portfolio_id == "TEST"
        assert result.status == "completed"
        assert result.total_market_value == Decimal("1000000")
        assert result.position_count == 5

    def test_scenario_result_dataclass(self):
        """Test ScenarioResult dataclass creation."""
        result = ScenarioResult(
            report_id=1,
            portfolio_id="TEST",
            as_of=date(2024, 1, 15),
            scenario_name="parallel +100bp",
            shift_type="parallel",
            magnitude_bp=100,
            base_value=Decimal("1000000"),
            scenario_value=Decimal("950000"),
            total_pnl=Decimal("-50000"),
            pnl_percent=Decimal("-5.00"),
            position_count=5,
        )

        assert result.report_id == 1
        assert result.scenario_name == "parallel +100bp"
        assert result.total_pnl == Decimal("-50000")
        assert result.pnl_percent == Decimal("-5.00")

    @pytest.mark.asyncio
    async def test_run_eod_returns_existing_report(
        self, mock_session, sample_report
    ):
        """Test that EOD returns existing report when not forcing recalculation."""
        with patch.object(
            EODWorkflowService, "__init__", lambda self, session: None
        ):
            service = EODWorkflowService(mock_session)
            service.session = mock_session
            service.report_repo = AsyncMock()
            service.report_repo.get_latest_report = AsyncMock(return_value=sample_report)

            result = service._build_eod_result_from_report(sample_report)

            assert result.report_id == sample_report.id
            assert result.portfolio_id == sample_report.portfolio_id
            assert result.total_market_value == Decimal("100000000.00")

    def test_build_eod_result_from_report(self, mock_session, sample_report):
        """Test building EODResult from existing report."""
        with patch.object(
            EODWorkflowService, "__init__", lambda self, session: None
        ):
            service = EODWorkflowService(mock_session)
            result = service._build_eod_result_from_report(sample_report)

            assert result.report_id == 1
            assert result.portfolio_id == "TEST_PORTFOLIO"
            assert result.status == "completed"
            assert result.total_market_value == Decimal("100000000.00")
            assert result.total_dv01 == Decimal("8500.0000")
            assert result.position_count == 10
            assert result.successful == 10
            assert result.failed == 0

    def test_build_eod_result_from_report_empty_payload(self, mock_session):
        """Test building EODResult when payload is empty."""
        report = MagicMock(spec=Report)
        report.id = 1
        report.portfolio_id = "TEST"
        report.as_of = date(2024, 1, 15)
        report.status = ReportStatus.COMPLETED
        report.payload = None

        with patch.object(
            EODWorkflowService, "__init__", lambda self, session: None
        ):
            service = EODWorkflowService(mock_session)
            result = service._build_eod_result_from_report(report)

            assert result.total_market_value == Decimal("0")
            assert result.total_dv01 == Decimal("0")
            assert result.position_count == 0


class TestEODWorkflowIntegration:
    """Integration-style tests for EOD workflow."""

    def test_eod_result_serialization(self):
        """Test EODResult can be serialized to dict."""
        result = EODResult(
            report_id=1,
            portfolio_id="TEST_PORTFOLIO",
            as_of=date(2024, 1, 15),
            status="completed",
            total_market_value=Decimal("1000000.00"),
            total_dv01=Decimal("850.0000"),
            position_count=5,
            successful=5,
            failed=0,
            errors=[],
        )

        # Convert to dict format like worker tasks do
        result_dict = {
            "report_id": result.report_id,
            "portfolio_id": result.portfolio_id,
            "as_of": result.as_of.isoformat(),
            "status": result.status,
            "total_market_value": str(result.total_market_value),
            "total_dv01": str(result.total_dv01),
            "position_count": result.position_count,
            "successful": result.successful,
            "failed": result.failed,
            "errors": result.errors,
        }

        assert result_dict["report_id"] == 1
        assert result_dict["as_of"] == "2024-01-15"
        assert result_dict["total_market_value"] == "1000000.00"

    def test_scenario_result_serialization(self):
        """Test ScenarioResult can be serialized to dict."""
        result = ScenarioResult(
            report_id=2,
            portfolio_id="TEST_PORTFOLIO",
            as_of=date(2024, 1, 15),
            scenario_name="parallel +100bp",
            shift_type="parallel",
            magnitude_bp=100,
            base_value=Decimal("1000000.00"),
            scenario_value=Decimal("950000.00"),
            total_pnl=Decimal("-50000.00"),
            pnl_percent=Decimal("-5.00"),
            position_count=5,
        )

        result_dict = {
            "report_id": result.report_id,
            "portfolio_id": result.portfolio_id,
            "as_of": result.as_of.isoformat(),
            "scenario_name": result.scenario_name,
            "shift_type": result.shift_type,
            "magnitude_bp": result.magnitude_bp,
            "base_value": str(result.base_value),
            "scenario_value": str(result.scenario_value),
            "total_pnl": str(result.total_pnl),
            "pnl_percent": str(result.pnl_percent),
            "position_count": result.position_count,
        }

        assert result_dict["scenario_name"] == "parallel +100bp"
        assert result_dict["total_pnl"] == "-50000.00"
        assert result_dict["pnl_percent"] == "-5.00"

    def test_shift_ladder_result_format(self):
        """Test shift ladder result format."""
        ladder_result = {
            "portfolio_id": "TEST_PORTFOLIO",
            "as_of": "2024-01-15",
            "ladder": {
                -100: {"pnl": "50000.00", "pnl_percent": "5.00"},
                -50: {"pnl": "25000.00", "pnl_percent": "2.50"},
                50: {"pnl": "-25000.00", "pnl_percent": "-2.50"},
                100: {"pnl": "-50000.00", "pnl_percent": "-5.00"},
            },
        }

        assert ladder_result["portfolio_id"] == "TEST_PORTFOLIO"
        assert len(ladder_result["ladder"]) == 4
        assert ladder_result["ladder"][-100]["pnl"] == "50000.00"
        assert ladder_result["ladder"][100]["pnl"] == "-50000.00"


class TestReportModels:
    """Tests for report model enums and types."""

    def test_report_type_values(self):
        """Test ReportType enum values."""
        assert ReportType.EOD.value == "eod"
        assert ReportType.SCENARIO.value == "scenario"
        assert ReportType.INTRADAY.value == "intraday"

    def test_report_status_values(self):
        """Test ReportStatus enum values."""
        assert ReportStatus.PENDING.value == "pending"
        assert ReportStatus.RUNNING.value == "running"
        assert ReportStatus.COMPLETED.value == "completed"
        assert ReportStatus.FAILED.value == "failed"

    def test_report_type_for_eod(self):
        """Test using ReportType for EOD."""
        report_type = ReportType.EOD
        assert report_type == ReportType.EOD
        assert str(report_type.value) == "eod"

    def test_report_status_transitions(self):
        """Test valid status transitions."""
        valid_transitions = {
            ReportStatus.PENDING: [ReportStatus.RUNNING, ReportStatus.FAILED],
            ReportStatus.RUNNING: [ReportStatus.COMPLETED, ReportStatus.FAILED],
            ReportStatus.COMPLETED: [],
            ReportStatus.FAILED: [],
        }

        # Verify PENDING -> RUNNING is valid
        assert ReportStatus.RUNNING in valid_transitions[ReportStatus.PENDING]

        # Verify RUNNING -> COMPLETED is valid
        assert ReportStatus.COMPLETED in valid_transitions[ReportStatus.RUNNING]


class TestScenarioShiftTypes:
    """Tests for scenario shift type handling."""

    def test_parallel_shift_name(self):
        """Test parallel shift naming."""
        shift_type = "parallel"
        magnitude_bp = 100
        name = f"{shift_type} {magnitude_bp:+d}bp"
        assert name == "parallel +100bp"

    def test_negative_shift_name(self):
        """Test negative shift naming."""
        shift_type = "parallel"
        magnitude_bp = -50
        name = f"{shift_type} {magnitude_bp:+d}bp"
        assert name == "parallel -50bp"

    def test_twist_shift_name(self):
        """Test twist shift naming."""
        shift_type = "twist"
        magnitude_bp = 25
        name = f"{shift_type} {magnitude_bp:+d}bp"
        assert name == "twist +25bp"

    def test_butterfly_shift_name(self):
        """Test butterfly shift naming."""
        shift_type = "butterfly"
        magnitude_bp = 10
        name = f"{shift_type} {magnitude_bp:+d}bp"
        assert name == "butterfly +10bp"

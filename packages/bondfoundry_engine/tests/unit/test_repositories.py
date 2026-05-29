"""Unit tests for repository classes."""

from datetime import date, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bondfoundry.models import Instrument, Trade, Position, Curve, CurvePoint, Report, Job
from bondfoundry.models.instrument import InstrumentType, CouponFrequency, DayCountConvention
from bondfoundry.models.trade import TradeSide, TradeSource
from bondfoundry.models.curve import CurveType, CurveSource
from bondfoundry.models.report import ReportType, ReportStatus
from bondfoundry.models.job import JobType, JobStatus
from bondfoundry.repositories import (
    InstrumentRepository,
    TradeRepository,
    PositionRepository,
    CurveRepository,
    ReportRepository,
    JobRepository,
)
from bondfoundry.repositories.base import BaseRepository


class TestBaseRepository:
    """Test BaseRepository base class using Instrument model."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    async def test_get_by_id_scoped_returns_entity(self, mock_session):
        """Test get_by_id_scoped returns entity when found."""
        # Use real Instrument model for SQLAlchemy select() compatibility
        repo = BaseRepository(mock_session, Instrument)

        mock_entity = MagicMock(id=1, isin="US912828XG55")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_entity
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_id_scoped(1, tenant_id="demo")

        assert result is not None
        mock_session.execute.assert_called_once()

    async def test_get_by_id_scoped_returns_none_when_not_found(self, mock_session):
        """Test get_by_id_scoped returns None when entity not found."""
        repo = BaseRepository(mock_session, Instrument)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_id_scoped(999, tenant_id="demo")

        assert result is None

    async def test_get_all_scoped_returns_list(self, mock_session):
        """Test get_all_scoped returns list of entities."""
        repo = BaseRepository(mock_session, Instrument)

        mock_entities = [MagicMock(id=1), MagicMock(id=2)]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_entities
        mock_session.execute.return_value = mock_result

        result = await repo.get_all_scoped(tenant_id="demo", limit=10, offset=0)

        assert len(result) == 2

    async def test_delete_scoped_returns_true_when_deleted(self, mock_session):
        """Test delete_scoped returns True when entity is deleted."""
        repo = BaseRepository(mock_session, Instrument)

        mock_result = MagicMock()
        mock_result.rowcount = 1
        mock_session.execute.return_value = mock_result

        result = await repo.delete_scoped(1, tenant_id="demo")

        assert result is True

    async def test_delete_scoped_returns_false_when_not_found(self, mock_session):
        """Test delete_scoped returns False when entity not found."""
        repo = BaseRepository(mock_session, Instrument)

        mock_result = MagicMock()
        mock_result.rowcount = 0
        mock_session.execute.return_value = mock_result

        result = await repo.delete_scoped(999, tenant_id="demo")

        assert result is False

    async def test_get_by_id_scoped_doubles_as_exists_check(self, mock_session):
        """A non-None scoped read is the replacement for the removed exists()."""
        repo = BaseRepository(mock_session, Instrument)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock(id=1)
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_id_scoped(1, tenant_id="demo")

        assert result is not None

    async def test_count_scoped_returns_total(self, mock_session):
        """Test count_scoped returns total number of entities."""
        repo = BaseRepository(mock_session, Instrument)

        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 42
        mock_session.execute.return_value = mock_result

        result = await repo.count_scoped(tenant_id="demo")

        assert result == 42


class TestInstrumentRepository:
    """Test InstrumentRepository."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def sample_instrument(self):
        """Create a sample instrument."""
        return MagicMock(
            id=1,
            isin="US912828XG55",
            name="US Treasury 2.5% 2030",
            currency="USD",
            issuer="US Treasury",
            instrument_type=InstrumentType.FIXED,
            coupon_rate=Decimal("2.5"),
            coupon_frequency=CouponFrequency.SEMIANNUAL,
            day_count=DayCountConvention.ACT_ACT,
            issue_date=date(2020, 1, 15),
            maturity_date=date(2030, 1, 15),
            face_value=Decimal("1000"),
        )

    async def test_get_by_isin_returns_instrument(self, mock_session, sample_instrument):
        """Test get_by_isin returns instrument when found."""
        repo = InstrumentRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_instrument
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_isin("US912828XG55", tenant_id="demo")

        assert result is not None
        assert result.isin == "US912828XG55"

    async def test_get_by_isin_returns_none_when_not_found(self, mock_session):
        """Test get_by_isin returns None when not found."""
        repo = InstrumentRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_isin("INVALID", tenant_id="demo")

        assert result is None

    async def test_get_by_currency_returns_instruments(self, mock_session, sample_instrument):
        """Test get_by_currency returns instruments for currency."""
        repo = InstrumentRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_instrument]
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_currency("USD", tenant_id="demo")

        assert len(result) == 1
        assert result[0].currency == "USD"


class TestTradeRepository:
    """Test TradeRepository."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def sample_trade(self):
        """Create a sample trade."""
        return MagicMock(
            id=1,
            portfolio_id="PORT001",
            isin="US912828XG55",
            side=TradeSide.BUY,
            quantity=Decimal("1000"),
            price=Decimal("99.5"),
            trade_date=date(2024, 1, 15),
            settlement_date=date(2024, 1, 17),
            source=TradeSource.API,
        )

    async def test_get_by_portfolio_returns_trades(self, mock_session, sample_trade):
        """Test get_by_portfolio returns trades for portfolio."""
        repo = TradeRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_trade]
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_portfolio("PORT001")

        assert len(result) == 1
        assert result[0].portfolio_id == "PORT001"

    async def test_get_by_isin_returns_trades(self, mock_session, sample_trade):
        """Test get_by_isin returns trades for instrument."""
        repo = TradeRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_trade]
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_isin("US912828XG55")

        assert len(result) == 1
        assert result[0].isin == "US912828XG55"

    async def test_get_by_date_range_returns_trades(self, mock_session, sample_trade):
        """Test get_by_date_range returns trades within range."""
        repo = TradeRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_trade]
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_date_range(
            date(2024, 1, 1),
            date(2024, 1, 31)
        )

        assert len(result) == 1


class TestPositionRepository:
    """Test PositionRepository."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def sample_position(self):
        """Create a sample position."""
        return MagicMock(
            id=1,
            portfolio_id="PORT001",
            isin="US912828XG55",
            as_of=date(2024, 1, 15),
            quantity=Decimal("1000"),
            cost_basis=Decimal("99500"),
        )

    async def test_get_by_portfolio_and_date_returns_positions(self, mock_session, sample_position):
        """Test get_by_portfolio_and_date returns positions."""
        repo = PositionRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_position]
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_portfolio_and_date("PORT001", date(2024, 1, 15))

        assert len(result) == 1
        assert result[0].portfolio_id == "PORT001"

    async def test_get_latest_positions_returns_positions(self, mock_session, sample_position):
        """Test get_latest_positions returns positions."""
        repo = PositionRepository(mock_session)

        # First call returns the date
        mock_date_result = MagicMock()
        mock_date_result.scalar_one_or_none.return_value = date(2024, 1, 15)

        # Second call returns positions
        mock_positions_result = MagicMock()
        mock_positions_result.scalars.return_value.all.return_value = [sample_position]

        mock_session.execute.side_effect = [mock_date_result, mock_positions_result]

        result = await repo.get_latest_positions("PORT001")

        assert len(result) == 1


class TestCurveRepository:
    """Test CurveRepository."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def sample_curve(self):
        """Create a sample curve with points."""
        curve = MagicMock(
            id=1,
            curve_date=date(2024, 1, 15),
            currency="USD",
            curve_type=CurveType.ZERO,
            source=CurveSource.MOCK,
            points=[
                MagicMock(term=Decimal("0.5"), rate=Decimal("5.0")),
                MagicMock(term=Decimal("1.0"), rate=Decimal("5.1")),
                MagicMock(term=Decimal("2.0"), rate=Decimal("5.2")),
            ]
        )
        return curve

    async def test_get_curve_with_points_returns_curve(self, mock_session, sample_curve):
        """Test get_curve_with_points returns curve with points."""
        repo = CurveRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_curve
        mock_session.execute.return_value = mock_result

        result = await repo.get_curve_with_points(
            curve_date=date(2024, 1, 15),
            currency="USD"
        )

        assert result is not None
        assert result.currency == "USD"

    async def test_get_latest_curve_returns_most_recent(self, mock_session, sample_curve):
        """Test get_latest_curve returns most recent curve."""
        repo = CurveRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_curve
        mock_session.execute.return_value = mock_result

        result = await repo.get_latest_curve("USD")

        assert result is not None


class TestReportRepository:
    """Test ReportRepository."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def sample_report(self):
        """Create a sample report."""
        return MagicMock(
            id=1,
            portfolio_id="PORT001",
            report_type=ReportType.EOD,
            status=ReportStatus.COMPLETED,
            as_of=date(2024, 1, 15),
            summary={"total_value": 1000000},
        )

    async def test_get_by_portfolio_and_date_returns_reports(self, mock_session, sample_report):
        """Test get_by_portfolio_and_date returns reports."""
        repo = ReportRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_report]
        mock_session.execute.return_value = mock_result

        result = await repo.get_by_portfolio_and_date("PORT001", date(2024, 1, 15))

        assert len(result) == 1

    async def test_get_reports_by_status_returns_matching(self, mock_session, sample_report):
        """Test get_reports_by_status returns reports with matching status."""
        repo = ReportRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_report]
        mock_session.execute.return_value = mock_result

        result = await repo.get_reports_by_status("completed")

        assert len(result) == 1


class TestJobRepository:
    """Test JobRepository."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def sample_job(self):
        """Create a sample job."""
        return MagicMock(
            id=1,
            job_type=JobType.RUN_EOD,
            status=JobStatus.PENDING,
            payload={"portfolio_id": "PORT001"},
            created_at=datetime.utcnow(),
        )

    async def test_get_pending_jobs_returns_pending(self, mock_session, sample_job):
        """Test get_pending_jobs returns pending jobs."""
        repo = JobRepository(mock_session)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_job]
        mock_session.execute.return_value = mock_result

        result = await repo.get_pending_jobs()

        assert len(result) == 1
        assert result[0].status == JobStatus.PENDING

    async def test_mark_as_running_updates_job(self, mock_session, sample_job):
        """Test mark_as_running updates job status to running."""
        repo = JobRepository(mock_session)

        # Mock get_by_id
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_job
        mock_session.execute.return_value = mock_result

        result = await repo.mark_as_running(1, "worker-1")

        # The job should be updated
        mock_session.flush.assert_called()

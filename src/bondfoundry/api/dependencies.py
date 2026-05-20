"""API dependencies for dependency injection."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..repositories import (
    CurveRepository,
    InstrumentRepository,
    JobRepository,
    PositionRepository,
    ReportRepository,
    TradeRepository,
)

# Database session dependency
AsyncSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
SessionDep = AsyncSessionDep  # Alias for convenience


# Repository dependencies
def get_instrument_repository(session: AsyncSessionDep) -> InstrumentRepository:
    """Get instrument repository."""
    return InstrumentRepository(session)


def get_trade_repository(session: AsyncSessionDep) -> TradeRepository:
    """Get trade repository."""
    return TradeRepository(session)


def get_position_repository(session: AsyncSessionDep) -> PositionRepository:
    """Get position repository."""
    return PositionRepository(session)


def get_curve_repository(session: AsyncSessionDep) -> CurveRepository:
    """Get curve repository."""
    return CurveRepository(session)


def get_report_repository(session: AsyncSessionDep) -> ReportRepository:
    """Get report repository."""
    return ReportRepository(session)


def get_job_repository(session: AsyncSessionDep) -> JobRepository:
    """Get job repository."""
    return JobRepository(session)


# Repository type annotations
InstrumentRepositoryDep = Annotated[InstrumentRepository, Depends(get_instrument_repository)]
TradeRepositoryDep = Annotated[TradeRepository, Depends(get_trade_repository)]
PositionRepositoryDep = Annotated[PositionRepository, Depends(get_position_repository)]
CurveRepositoryDep = Annotated[CurveRepository, Depends(get_curve_repository)]
ReportRepositoryDep = Annotated[ReportRepository, Depends(get_report_repository)]
JobRepositoryDep = Annotated[JobRepository, Depends(get_job_repository)]

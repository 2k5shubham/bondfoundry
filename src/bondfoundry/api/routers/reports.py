"""Reports API router."""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from ..dependencies import SessionDep
from ...models.report import ReportStatus, ReportType
from ...repositories import ReportRepository
from ...services import EODWorkflowService
from ...schemas.report import (
    EODRequest,
    EODResponse,
    ReportResponse,
    ReportSummaryResponse,
    ScenarioAnalysisRequest,
    ScenarioAnalysisResponse,
    ShiftLadderRequest,
    ShiftLadderResponse,
    ShiftLadderResultItem,
)
from ...schemas import ErrorResponse

router = APIRouter(
    prefix="/reports",
    tags=["reports"],
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)


@router.get(
    "/{report_id}",
    response_model=ReportResponse,
    summary="Get report by ID",
    description="Retrieve a specific report with all items",
)
async def get_report(
    report_id: int,
    session: SessionDep,
) -> ReportResponse:
    """Get a specific report by ID."""
    repo = ReportRepository(session)
    report = await repo.get_report_with_items(report_id)

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report {report_id} not found",
        )

    return ReportResponse(
        id=report.id,
        portfolio_id=report.portfolio_id,
        as_of=report.as_of,
        type=report.type.value,
        status=report.status.value,
        payload=report.payload,
        error_message=report.error_message,
        created_at=report.created_at,
        items=[
            {
                "id": item.id,
                "isin": item.isin,
                "quantity": item.quantity,
                "clean_price": item.clean_price,
                "dirty_price": item.dirty_price,
                "accrued_interest": item.accrued_interest,
                "market_value": item.market_value,
                "dv01": item.dv01,
                "duration": item.duration,
            }
            for item in report.items
        ],
    )


@router.get(
    "/",
    response_model=List[ReportSummaryResponse],
    summary="List reports",
    description="List reports with optional filters",
)
async def list_reports(
    session: SessionDep,
    portfolio_id: Optional[str] = Query(None, description="Filter by portfolio ID"),
    as_of: Optional[date] = Query(None, description="Filter by valuation date"),
    report_type: Optional[str] = Query(None, description="Filter by report type"),
    report_status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=200, description="Maximum results"),
) -> List[ReportSummaryResponse]:
    """List reports with optional filters."""
    repo = ReportRepository(session)

    if portfolio_id and as_of:
        reports = await repo.get_by_portfolio_and_date(
            portfolio_id, as_of, report_type, limit
        )
    elif report_status:
        reports = await repo.get_reports_by_status(report_status, limit)
    else:
        # Get all recent reports
        reports = await repo.get_reports_by_status(ReportStatus.COMPLETED.value, limit)

    return [
        ReportSummaryResponse(
            id=r.id,
            portfolio_id=r.portfolio_id,
            as_of=r.as_of,
            type=r.type.value,
            status=r.status.value,
            created_at=r.created_at,
        )
        for r in reports
    ]


@router.get(
    "/portfolio/{portfolio_id}/latest",
    response_model=ReportResponse,
    summary="Get latest report for portfolio",
    description="Get the most recent completed report for a portfolio",
)
async def get_latest_report(
    portfolio_id: str,
    session: SessionDep,
    report_type: str = Query("eod", description="Report type"),
    up_to_date: Optional[date] = Query(None, description="Latest date to consider"),
) -> ReportResponse:
    """Get latest report for a portfolio."""
    repo = ReportRepository(session)
    report = await repo.get_latest_report(portfolio_id, report_type, up_to_date)

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No {report_type} report found for portfolio {portfolio_id}",
        )

    return ReportResponse(
        id=report.id,
        portfolio_id=report.portfolio_id,
        as_of=report.as_of,
        type=report.type.value,
        status=report.status.value,
        payload=report.payload,
        error_message=report.error_message,
        created_at=report.created_at,
        items=[
            {
                "id": item.id,
                "isin": item.isin,
                "quantity": item.quantity,
                "clean_price": item.clean_price,
                "dirty_price": item.dirty_price,
                "accrued_interest": item.accrued_interest,
                "market_value": item.market_value,
                "dv01": item.dv01,
                "duration": item.duration,
            }
            for item in report.items
        ],
    )


@router.post(
    "/eod",
    response_model=EODResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run EOD valuation",
    description="Run end-of-day valuation for a portfolio",
)
async def run_eod_valuation(
    request: EODRequest,
    session: SessionDep,
) -> EODResponse:
    """Run EOD valuation for a portfolio."""
    service = EODWorkflowService(session)

    result = await service.run_eod_valuation(
        portfolio_id=request.portfolio_id,
        as_of=request.as_of,
        position_date=request.position_date,
        force_recalculate=request.force_recalculate,
    )

    return EODResponse(
        report_id=result.report_id,
        portfolio_id=result.portfolio_id,
        as_of=result.as_of,
        status=result.status,
        total_market_value=result.total_market_value,
        total_dv01=result.total_dv01,
        position_count=result.position_count,
        successful=result.successful,
        failed=result.failed,
        errors=result.errors,
    )


@router.post(
    "/scenario",
    response_model=ScenarioAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run scenario analysis",
    description="Run scenario analysis on a portfolio",
)
async def run_scenario_analysis(
    request: ScenarioAnalysisRequest,
    session: SessionDep,
) -> ScenarioAnalysisResponse:
    """Run scenario analysis on a portfolio."""
    service = EODWorkflowService(session)

    result = await service.run_scenario_analysis(
        portfolio_id=request.portfolio_id,
        as_of=request.as_of,
        shift_type=request.shift_type,
        magnitude_bp=request.magnitude_bp,
        position_date=request.position_date,
        custom_shifts=request.custom_shifts,
    )

    return ScenarioAnalysisResponse(
        report_id=result.report_id,
        portfolio_id=result.portfolio_id,
        as_of=result.as_of,
        scenario_name=result.scenario_name,
        shift_type=result.shift_type,
        magnitude_bp=result.magnitude_bp,
        base_value=result.base_value,
        scenario_value=result.scenario_value,
        total_pnl=result.total_pnl,
        pnl_percent=result.pnl_percent,
        position_count=result.position_count,
    )


@router.post(
    "/shift-ladder",
    response_model=ShiftLadderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run shift ladder analysis",
    description="Run shift ladder analysis on a portfolio",
)
async def run_shift_ladder(
    request: ShiftLadderRequest,
    session: SessionDep,
) -> ShiftLadderResponse:
    """Run shift ladder analysis on a portfolio."""
    service = EODWorkflowService(session)

    result = await service.run_shift_ladder(
        portfolio_id=request.portfolio_id,
        as_of=request.as_of,
        shifts_bp=request.shifts_bp,
        position_date=request.position_date,
    )

    # Convert ladder results to proper format
    ladder = {}
    for shift_bp, data in result["ladder"].items():
        from decimal import Decimal
        ladder[shift_bp] = ShiftLadderResultItem(
            pnl=Decimal(data["pnl"]),
            pnl_percent=Decimal(data["pnl_percent"]),
        )

    return ShiftLadderResponse(
        portfolio_id=result["portfolio_id"],
        as_of=date.fromisoformat(result["as_of"]),
        ladder=ladder,
    )


@router.delete(
    "/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete report",
    description="Delete a report and its items",
)
async def delete_report(
    report_id: int,
    session: SessionDep,
) -> None:
    """Delete a report."""
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report {report_id} not found",
        )

    await repo.delete(report_id)
    await session.commit()

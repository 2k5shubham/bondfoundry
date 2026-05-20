"""Dramatiq worker entry point."""

import asyncio
import logging
from collections.abc import Coroutine
from datetime import date
from typing import Any, Literal, TypeVar, cast

import dramatiq
from dramatiq.brokers.redis import RedisBroker

from .config import get_settings

logger = logging.getLogger(__name__)

# Configure Redis broker
settings = get_settings()
redis_broker = RedisBroker(url=settings.redis_url)
dramatiq.set_broker(redis_broker)

T = TypeVar("T")


def run_async(coro: Coroutine[Any, Any, T]) -> T:
    """Run an async coroutine in synchronous context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@dramatiq.actor
def health_check_task() -> str:
    """Basic health check task for worker testing."""
    return "Worker is healthy"


@dramatiq.actor(max_retries=3, min_backoff=10000, max_backoff=60000)
def ingest_curves_task(
    currencies: list[str] | None = None,
    source: str = "mock",
    force_update: bool = False,
) -> dict[str, Any]:
    """Background task to ingest yield curves.

    Args:
        currencies: List of currencies to fetch (defaults to EUR, USD, GBP)
        source: Provider source (ecb, mock)
        force_update: Whether to replace existing curves

    Returns:
        Dictionary with ingestion results
    """
    logger.info(f"Starting curve ingestion: currencies={currencies}, source={source}")

    async def _ingest() -> dict[str, Any]:
        from .database import get_db_session
        from .services import MarketDataService

        async for session in get_db_session():
            service = MarketDataService(session, default_source=source)
            result = await service.ingest_batch(
                currencies=currencies,
                source=source,
                force_update=force_update,
            )
            return {
                "total": result.total_attempted,
                "successful": result.successful,
                "failed": result.failed,
                "success_rate": result.success_rate,
            }
        raise RuntimeError("Database session not available")

    result = run_async(_ingest())
    logger.info(f"Curve ingestion completed: {result}")
    return result


@dramatiq.actor(max_retries=3, min_backoff=10000, max_backoff=60000)
def ingest_curve_task(
    currency: str,
    curve_date: str | None = None,
    source: str = "mock",
    force_update: bool = False,
) -> dict[str, Any]:
    """Background task to ingest a single yield curve.

    Args:
        currency: Currency code (EUR, USD, etc.)
        curve_date: ISO date string (YYYY-MM-DD) or None for latest
        source: Provider source
        force_update: Whether to replace existing curve

    Returns:
        Dictionary with ingestion result
    """
    parsed_date = date.fromisoformat(curve_date) if curve_date else None
    logger.info(f"Starting single curve ingestion: {currency} {parsed_date} from {source}")

    async def _ingest() -> dict[str, Any]:
        from .database import get_db_session
        from .services import MarketDataService

        async for session in get_db_session():
            service = MarketDataService(session, default_source=source)
            result = await service.ingest_curve(
                currency=currency,
                curve_date=parsed_date,
                source=source,
                force_update=force_update,
            )
            return {
                "success": result.success,
                "curve_id": result.curve_id,
                "currency": result.currency,
                "date": result.curve_date.isoformat() if result.curve_date else None,
                "points_count": result.points_count,
                "message": result.message,
            }
        raise RuntimeError("Database session not available")

    result = run_async(_ingest())
    logger.info(f"Single curve ingestion completed: {result}")
    return result


@dramatiq.actor(max_retries=1)
def check_stale_curves_task(
    max_age_days: int = 1,
    auto_refresh: bool = False,
    source: str = "mock",
) -> dict[str, Any]:
    """Check for stale curves and optionally refresh them.

    Args:
        max_age_days: Maximum age in days before curve is stale
        auto_refresh: Whether to automatically refresh stale curves
        source: Provider source for refresh

    Returns:
        Dictionary with stale currencies and refresh status
    """
    logger.info(f"Checking for stale curves (max_age={max_age_days} days)")

    async def _check() -> dict[str, Any]:
        from .database import get_db_session
        from .services import MarketDataService

        async for session in get_db_session():
            service = MarketDataService(session, default_source=source)
            stale = await service.check_stale_curves(max_age_days=max_age_days)

            refresh_result = None
            if auto_refresh and stale:
                result = await service.ingest_batch(
                    currencies=stale,
                    source=source,
                    force_update=True,
                )
                refresh_result = {
                    "refreshed": result.successful,
                    "failed": result.failed,
                }

            return {
                "stale_currencies": stale,
                "stale_count": len(stale),
                "refresh_result": refresh_result,
            }
        raise RuntimeError("Database session not available")

    result = run_async(_check())
    logger.info(f"Stale curve check completed: {result}")
    return result


@dramatiq.actor(max_retries=3, min_backoff=10000, max_backoff=60000)
def run_eod_task(
    portfolio_id: str,
    as_of_date: str,
    position_date: str | None = None,
    force_recalculate: bool = False,
) -> dict[str, Any]:
    """Background task to run EOD valuation for a portfolio.

    Args:
        portfolio_id: Portfolio identifier
        as_of_date: Valuation date (YYYY-MM-DD)
        position_date: Position snapshot date (defaults to as_of_date)
        force_recalculate: Whether to recalculate if report exists

    Returns:
        Dictionary with EOD valuation results
    """
    logger.info(f"Starting EOD valuation: portfolio={portfolio_id}, as_of={as_of_date}")

    async def _run_eod() -> dict[str, Any]:
        from .database import get_db_session
        from .services import EODWorkflowService

        async for session in get_db_session():
            service = EODWorkflowService(session)
            result = await service.run_eod_valuation(
                portfolio_id=portfolio_id,
                as_of=date.fromisoformat(as_of_date),
                position_date=date.fromisoformat(position_date) if position_date else None,
                force_recalculate=force_recalculate,
            )
            return {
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
        raise RuntimeError("Database session not available")

    result = run_async(_run_eod())
    logger.info(f"EOD valuation completed: report_id={result['report_id']}, status={result['status']}")
    return result


@dramatiq.actor(max_retries=3, min_backoff=10000, max_backoff=60000)
def run_batch_eod_task(
    portfolio_ids: list[str],
    as_of_date: str,
    force_recalculate: bool = False,
) -> dict[str, Any]:
    """Background task to run EOD valuation for multiple portfolios.

    Args:
        portfolio_ids: List of portfolio identifiers
        as_of_date: Valuation date (YYYY-MM-DD)
        force_recalculate: Whether to recalculate if reports exist

    Returns:
        Dictionary with batch EOD results
    """
    logger.info(f"Starting batch EOD valuation: {len(portfolio_ids)} portfolios, as_of={as_of_date}")

    async def _run_batch_eod() -> dict[str, Any]:
        from .database import get_db_session
        from .services import EODWorkflowService

        results = []
        errors = []

        async for session in get_db_session():
            service = EODWorkflowService(session)

            for portfolio_id in portfolio_ids:
                try:
                    result = await service.run_eod_valuation(
                        portfolio_id=portfolio_id,
                        as_of=date.fromisoformat(as_of_date),
                        force_recalculate=force_recalculate,
                    )
                    results.append({
                        "portfolio_id": result.portfolio_id,
                        "report_id": result.report_id,
                        "status": result.status,
                        "total_market_value": str(result.total_market_value),
                    })
                except Exception as e:
                    errors.append(f"{portfolio_id}: {str(e)}")

            return {
                "as_of": as_of_date,
                "total_portfolios": len(portfolio_ids),
                "successful": len(results),
                "failed": len(errors),
                "results": results,
                "errors": errors,
            }
        raise RuntimeError("Database session not available")

    result = run_async(_run_batch_eod())
    logger.info(f"Batch EOD completed: {result['successful']} successful, {result['failed']} failed")
    return result


@dramatiq.actor(max_retries=3, min_backoff=10000, max_backoff=60000)
def run_scenario_task(
    portfolio_id: str,
    as_of_date: str,
    shift_type: str = "parallel",
    magnitude_bp: int = 100,
    position_date: str | None = None,
) -> dict[str, Any]:
    """Background task to run scenario analysis for a portfolio.

    Args:
        portfolio_id: Portfolio identifier
        as_of_date: Valuation date (YYYY-MM-DD)
        shift_type: Type of shift (parallel, twist, butterfly)
        magnitude_bp: Shift magnitude in basis points
        position_date: Position snapshot date

    Returns:
        Dictionary with scenario analysis results
    """
    logger.info(f"Starting scenario analysis: portfolio={portfolio_id}, {shift_type} {magnitude_bp}bp")

    async def _run_scenario() -> dict[str, Any]:
        from .database import get_db_session
        from .services import EODWorkflowService

        async for session in get_db_session():
            service = EODWorkflowService(session)
            result = await service.run_scenario_analysis(
                portfolio_id=portfolio_id,
                as_of=date.fromisoformat(as_of_date),
                shift_type=cast(Literal["parallel", "twist", "butterfly", "custom"], shift_type),
                magnitude_bp=magnitude_bp,
                position_date=date.fromisoformat(position_date) if position_date else None,
            )
            return {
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
        raise RuntimeError("Database session not available")

    result = run_async(_run_scenario())
    logger.info(f"Scenario analysis completed: P&L={result['total_pnl']}")
    return result


@dramatiq.actor(max_retries=2, min_backoff=5000, max_backoff=30000)
def run_shift_ladder_task(
    portfolio_id: str,
    as_of_date: str,
    shifts_bp: list[int] | None = None,
    position_date: str | None = None,
) -> dict[str, Any]:
    """Background task to run shift ladder analysis for a portfolio.

    Args:
        portfolio_id: Portfolio identifier
        as_of_date: Valuation date (YYYY-MM-DD)
        shifts_bp: List of shifts in basis points
        position_date: Position snapshot date

    Returns:
        Dictionary with shift ladder results
    """
    shifts_bp = shifts_bp or [-100, -50, -25, -10, 10, 25, 50, 100]
    logger.info(f"Starting shift ladder analysis: portfolio={portfolio_id}, shifts={shifts_bp}")

    async def _run_ladder() -> dict[str, Any]:
        from .database import get_db_session
        from .services import EODWorkflowService

        async for session in get_db_session():
            service = EODWorkflowService(session)
            result = await service.run_shift_ladder(
                portfolio_id=portfolio_id,
                as_of=date.fromisoformat(as_of_date),
                shifts_bp=shifts_bp,
                position_date=date.fromisoformat(position_date) if position_date else None,
            )
            return result
        raise RuntimeError("Database session not available")

    result = run_async(_run_ladder())
    logger.info(f"Shift ladder analysis completed for portfolio {portfolio_id}")
    return result


@dramatiq.actor(max_retries=2, min_backoff=5000, max_backoff=30000)
def batch_pricing_task(
    isins: list[str],
    as_of_date: str,
    curve_id: int | None = None,
) -> dict[str, Any]:
    """Background task to price multiple bonds.

    Args:
        isins: List of ISINs to price
        as_of_date: Valuation date (YYYY-MM-DD)
        curve_id: Optional curve ID to use

    Returns:
        Dictionary with pricing results
    """
    logger.info(f"Starting batch pricing: {len(isins)} bonds as of {as_of_date}")

    async def _price() -> dict[str, Any]:
        from .database import get_db_session
        from .domain.entities import CurvePoint, YieldCurve
        from .engines import BondPricingEngine, CashflowEngine
        from .repositories import CurveRepository, InstrumentRepository

        async for session in get_db_session():
            instrument_repo = InstrumentRepository(session)
            curve_repo = CurveRepository(session)

            cashflow_engine = CashflowEngine()
            pricing_engine = BondPricingEngine(cashflow_engine)

            valuation_date = date.fromisoformat(as_of_date)
            results = []
            errors = []

            for isin in isins:
                try:
                    # Get instrument
                    instrument = await instrument_repo.get_by_isin(isin)
                    if not instrument:
                        errors.append(f"{isin}: Instrument not found")
                        continue

                    # Get curve
                    if curve_id:
                        db_curve = await curve_repo.get_by_id(curve_id)
                    else:
                        db_curve = await curve_repo.get_latest_curve(instrument.currency)

                    if not db_curve:
                        errors.append(f"{isin}: No curve found for {instrument.currency}")
                        continue

                    # Convert to domain curve
                    domain_points = [
                        CurvePoint(term=p.term, rate=p.rate, maturity_date=p.maturity_date)
                        for p in db_curve.points
                    ]
                    curve = YieldCurve(
                        date=db_curve.date,
                        currency=db_curve.currency,
                        points=domain_points,
                        type=db_curve.type.value,
                    )

                    # Price
                    result = pricing_engine.price_bond(instrument, curve, valuation_date)
                    results.append({
                        "isin": result.isin,
                        "clean_price": str(result.clean_price),
                        "dirty_price": str(result.dirty_price),
                        "accrued_interest": str(result.accrued_interest),
                        "ytm": str(result.yield_to_maturity) if result.yield_to_maturity else None,
                    })

                except Exception as e:
                    errors.append(f"{isin}: {str(e)}")

            return {
                "as_of": as_of_date,
                "successful": len(results),
                "failed": len(errors),
                "results": results,
                "errors": errors,
            }
        raise RuntimeError("Database session not available")

    result = run_async(_price())
    logger.info(f"Batch pricing completed: {result['successful']} successful, {result['failed']} failed")
    return result


@dramatiq.actor(max_retries=2, min_backoff=5000, max_backoff=30000)
def calculate_portfolio_risk_task(
    isins: list[str],
    as_of_date: str,
    position_sizes: dict | None = None,
) -> dict[str, Any]:
    """Background task to calculate risk metrics for a portfolio.

    Args:
        isins: List of ISINs in the portfolio
        as_of_date: Valuation date (YYYY-MM-DD)
        position_sizes: Optional dict of ISIN -> position size

    Returns:
        Dictionary with risk metrics per bond and portfolio totals
    """
    from decimal import Decimal

    logger.info(f"Starting portfolio risk calculation: {len(isins)} bonds as of {as_of_date}")

    async def _calculate() -> dict[str, Any]:
        from .database import get_db_session
        from .domain.entities import CurvePoint, YieldCurve
        from .engines import BondPricingEngine, BondRiskEngine, CashflowEngine
        from .repositories import CurveRepository, InstrumentRepository

        async for session in get_db_session():
            instrument_repo = InstrumentRepository(session)
            curve_repo = CurveRepository(session)

            cashflow_engine = CashflowEngine()
            pricing_engine = BondPricingEngine(cashflow_engine)
            risk_engine = BondRiskEngine(pricing_engine, cashflow_engine)

            valuation_date = date.fromisoformat(as_of_date)
            results = []
            errors = []
            total_dv01 = Decimal("0")

            for isin in isins:
                try:
                    position_size = Decimal(str(position_sizes.get(isin, 1))) if position_sizes else Decimal("1")

                    # Get instrument
                    instrument = await instrument_repo.get_by_isin(isin)
                    if not instrument:
                        errors.append(f"{isin}: Instrument not found")
                        continue

                    # Get curve
                    db_curve = await curve_repo.get_latest_curve(instrument.currency)
                    if not db_curve:
                        errors.append(f"{isin}: No curve found for {instrument.currency}")
                        continue

                    # Convert to domain curve
                    domain_points = [
                        CurvePoint(term=p.term, rate=p.rate, maturity_date=p.maturity_date)
                        for p in db_curve.points
                    ]
                    curve = YieldCurve(
                        date=db_curve.date,
                        currency=db_curve.currency,
                        points=domain_points,
                        type=db_curve.type.value,
                    )

                    # Calculate risk
                    measures = risk_engine.calculate_risk_measures(
                        instrument, curve, valuation_date, position_size
                    )

                    results.append({
                        "isin": isin,
                        "position_size": str(position_size),
                        "dv01": str(measures.dv01),
                        "duration": str(measures.duration),
                        "convexity": str(measures.convexity) if measures.convexity else None,
                    })
                    total_dv01 += measures.dv01

                except Exception as e:
                    errors.append(f"{isin}: {str(e)}")

            return {
                "as_of": as_of_date,
                "bond_count": len(results),
                "total_dv01": str(total_dv01),
                "results": results,
                "errors": errors,
            }
        raise RuntimeError("Database session not available")

    result = run_async(_calculate())
    logger.info(f"Portfolio risk calculation completed: {result['bond_count']} bonds, total DV01={result['total_dv01']}")
    return result


@dramatiq.actor(max_retries=2, min_backoff=5000, max_backoff=30000)
def run_portfolio_scenario_task(
    isins: list[str],
    as_of_date: str,
    shift_type: str = "parallel",
    magnitude_bp: int = 100,
    position_sizes: dict | None = None,
) -> dict[str, Any]:
    """Background task to run scenario analysis on a portfolio.

    Args:
        isins: List of ISINs in the portfolio
        as_of_date: Valuation date (YYYY-MM-DD)
        shift_type: Type of shift (parallel, twist, butterfly)
        magnitude_bp: Shift magnitude in basis points
        position_sizes: Optional dict of ISIN -> position size

    Returns:
        Dictionary with scenario P&L per bond and portfolio totals
    """
    from decimal import Decimal

    logger.info(f"Starting portfolio scenario: {len(isins)} bonds, {shift_type} {magnitude_bp}bp")

    async def _run_scenario() -> dict[str, Any]:
        from .database import get_db_session
        from .domain.entities import CurvePoint, ScenarioShift, YieldCurve
        from .engines import BondPricingEngine, BondRiskEngine, CashflowEngine
        from .repositories import CurveRepository, InstrumentRepository

        async for session in get_db_session():
            instrument_repo = InstrumentRepository(session)
            curve_repo = CurveRepository(session)

            cashflow_engine = CashflowEngine()
            pricing_engine = BondPricingEngine(cashflow_engine)
            risk_engine = BondRiskEngine(pricing_engine, cashflow_engine)

            valuation_date = date.fromisoformat(as_of_date)
            results = []
            errors = []
            total_pnl = Decimal("0")
            total_base_value = Decimal("0")

            shift = ScenarioShift(
                name=f"{shift_type} {magnitude_bp}bp",
                shift_type=cast(Literal["parallel", "twist", "butterfly", "custom"], shift_type),
                magnitude=Decimal(magnitude_bp),
            )

            for isin in isins:
                try:
                    position_size = Decimal(str(position_sizes.get(isin, 1))) if position_sizes else Decimal("1")

                    # Get instrument
                    instrument = await instrument_repo.get_by_isin(isin)
                    if not instrument:
                        errors.append(f"{isin}: Instrument not found")
                        continue

                    # Get curve
                    db_curve = await curve_repo.get_latest_curve(instrument.currency)
                    if not db_curve:
                        errors.append(f"{isin}: No curve found for {instrument.currency}")
                        continue

                    # Convert to domain curve
                    domain_points = [
                        CurvePoint(term=p.term, rate=p.rate, maturity_date=p.maturity_date)
                        for p in db_curve.points
                    ]
                    curve = YieldCurve(
                        date=db_curve.date,
                        currency=db_curve.currency,
                        points=domain_points,
                        type=db_curve.type.value,
                    )

                    # Get base value
                    base_result = pricing_engine.price_bond(instrument, curve, valuation_date)
                    base_value = (
                        base_result.dirty_price
                        * position_size
                        * instrument.face_value
                        / Decimal("100")
                    )

                    # Run scenario
                    pnl = risk_engine.run_scenario(
                        instrument, curve, shift, valuation_date, position_size
                    )

                    results.append({
                        "isin": isin,
                        "position_size": str(position_size),
                        "base_value": str(base_value.quantize(Decimal("0.01"))),
                        "pnl": str(pnl),
                    })
                    total_pnl += pnl
                    total_base_value += base_value

                except Exception as e:
                    errors.append(f"{isin}: {str(e)}")

            pnl_percent = (total_pnl / total_base_value * Decimal("100")) if total_base_value else Decimal("0")

            return {
                "as_of": as_of_date,
                "scenario": f"{shift_type} {magnitude_bp}bp",
                "bond_count": len(results),
                "total_base_value": str(total_base_value.quantize(Decimal("0.01"))),
                "total_pnl": str(total_pnl.quantize(Decimal("0.01"))),
                "pnl_percent": str(pnl_percent.quantize(Decimal("0.01"))),
                "results": results,
                "errors": errors,
            }
        raise RuntimeError("Database session not available")

    result = run_async(_run_scenario())
    logger.info(f"Portfolio scenario completed: total P&L={result['total_pnl']}")
    return result


if __name__ == "__main__":
    # This allows running worker with: python -m dramatiq bondfoundry.workers
    pass

#!/usr/bin/env python3
"""BondFoundry CLI - Command-line interface for common operations.

Usage:
    python scripts/cli.py <command> [options]

Commands:
    instruments  - Manage bond instruments
    curves       - Manage yield curves
    pricing      - Price bonds and calculate risk
    reports      - Run EOD and scenario reports
    health       - Check system health

Examples:
    # List instruments
    python scripts/cli.py instruments list

    # Ingest curves
    python scripts/cli.py curves ingest --currency EUR --source mock

    # Price a bond
    python scripts/cli.py pricing price --isin US912828XG55 --as-of 2024-01-15

    # Run EOD valuation
    python scripts/cli.py reports eod --portfolio PORTFOLIO_001 --as-of 2024-01-15
"""

import argparse
import asyncio
import json
import sys
from datetime import date
from decimal import Decimal


def get_session():
    """Get async database session."""
    from bondfoundry.database import get_db_session

    return get_db_session()


async def cmd_instruments_list(args):
    """List instruments."""
    from bondfoundry.repositories import InstrumentRepository

    async for session in get_session():
        repo = InstrumentRepository(session)

        if args.currency:
            instruments = await repo.get_by_currency(args.currency, limit=args.limit)
        elif args.issuer:
            instruments = await repo.get_by_issuer(args.issuer, limit=args.limit)
        else:
            instruments = await repo.get_all(limit=args.limit)

        if args.json:
            data = [
                {
                    "isin": i.isin,
                    "issuer": i.issuer,
                    "currency": i.currency,
                    "coupon": str(i.coupon),
                    "maturity_date": i.maturity_date.isoformat(),
                }
                for i in instruments
            ]
            print(json.dumps(data, indent=2))
        else:
            print(f"{'ISIN':<14} {'Issuer':<20} {'Currency':<8} {'Coupon':<8} {'Maturity':<12}")
            print("-" * 70)
            for i in instruments:
                print(
                    f"{i.isin:<14} {i.issuer[:20]:<20} {i.currency:<8} {i.coupon:<8} {i.maturity_date}"
                )

        print(f"\nTotal: {len(instruments)} instruments")


async def cmd_instruments_get(args):
    """Get instrument by ISIN."""
    from bondfoundry.repositories import InstrumentRepository

    async for session in get_session():
        repo = InstrumentRepository(session)
        instrument = await repo.get_by_isin(args.isin)

        if not instrument:
            print(f"Instrument {args.isin} not found", file=sys.stderr)
            sys.exit(1)

        if args.json:
            data = {
                "isin": instrument.isin,
                "issuer": instrument.issuer,
                "currency": instrument.currency,
                "coupon": str(instrument.coupon),
                "frequency": instrument.frequency.value,
                "day_count": instrument.day_count.value,
                "issue_date": instrument.issue_date.isoformat(),
                "maturity_date": instrument.maturity_date.isoformat(),
                "face_value": str(instrument.face_value),
            }
            print(json.dumps(data, indent=2))
        else:
            print(f"ISIN:         {instrument.isin}")
            print(f"Issuer:       {instrument.issuer}")
            print(f"Currency:     {instrument.currency}")
            print(f"Coupon:       {instrument.coupon}%")
            print(f"Frequency:    {instrument.frequency.value}")
            print(f"Day Count:    {instrument.day_count.value}")
            print(f"Issue Date:   {instrument.issue_date}")
            print(f"Maturity:     {instrument.maturity_date}")
            print(f"Face Value:   {instrument.face_value}")


async def cmd_curves_list(args):
    """List yield curves."""
    from bondfoundry.repositories import CurveRepository

    async for session in get_session():
        repo = CurveRepository(session)

        if args.currency:
            curves = await repo.get_by_currency(args.currency, limit=args.limit)
        else:
            curves = await repo.get_all(limit=args.limit)

        if args.json:
            data = [
                {
                    "id": c.id,
                    "date": c.date.isoformat(),
                    "currency": c.currency,
                    "type": c.type.value,
                    "points": len(c.points) if c.points else 0,
                }
                for c in curves
            ]
            print(json.dumps(data, indent=2))
        else:
            print(f"{'ID':<6} {'Date':<12} {'Currency':<10} {'Type':<12} {'Points':<8}")
            print("-" * 55)
            for c in curves:
                points = len(c.points) if c.points else 0
                print(f"{c.id:<6} {c.date} {c.currency:<10} {c.type.value:<12} {points:<8}")

        print(f"\nTotal: {len(curves)} curves")


async def cmd_curves_ingest(args):
    """Ingest yield curves."""
    from bondfoundry.services import MarketDataService

    curve_date = date.fromisoformat(args.date) if args.date else None

    async for session in get_session():
        service = MarketDataService(session, default_source=args.source)

        if args.batch:
            currencies = args.currency.split(",") if args.currency else ["EUR", "USD", "GBP"]
            result = await service.ingest_batch(
                currencies=currencies,
                source=args.source,
                force_update=args.force,
            )
            print("Batch ingestion complete:")
            print(f"  Total attempted: {result.total_attempted}")
            print(f"  Successful: {result.successful}")
            print(f"  Failed: {result.failed}")
            print(f"  Success rate: {result.success_rate:.1%}")
        else:
            currency = args.currency or "EUR"
            result = await service.ingest_curve(
                currency=currency,
                curve_date=curve_date,
                source=args.source,
                force_update=args.force,
            )
            if result.success:
                print("Curve ingested successfully:")
                print(f"  Curve ID: {result.curve_id}")
                print(f"  Currency: {result.currency}")
                print(f"  Date: {result.curve_date}")
                print(f"  Points: {result.points_count}")
            else:
                print(f"Ingestion failed: {result.message}", file=sys.stderr)
                sys.exit(1)


async def cmd_curves_show(args):
    """Show curve details."""
    from bondfoundry.repositories import CurveRepository

    async for session in get_session():
        repo = CurveRepository(session)

        if args.id:
            curve = await repo.get_by_id(args.id)
        else:
            curve = await repo.get_latest_curve(args.currency)

        if not curve:
            print("Curve not found", file=sys.stderr)
            sys.exit(1)

        if args.json:
            data = {
                "id": curve.id,
                "date": curve.date.isoformat(),
                "currency": curve.currency,
                "type": curve.type.value,
                "points": [{"term": str(p.term), "rate": str(p.rate)} for p in curve.points],
            }
            print(json.dumps(data, indent=2))
        else:
            print(f"Curve ID:  {curve.id}")
            print(f"Date:      {curve.date}")
            print(f"Currency:  {curve.currency}")
            print(f"Type:      {curve.type.value}")
            print(f"\n{'Term':<8} {'Rate':<10}")
            print("-" * 20)
            for p in curve.points:
                print(f"{float(p.term):<8.2f} {float(p.rate) * 100:<10.4f}%")


async def cmd_pricing_price(args):
    """Price a bond."""
    from bondfoundry.domain.entities import CurvePoint, YieldCurve
    from bondfoundry.engines import BondPricingEngine, CashflowEngine
    from bondfoundry.repositories import CurveRepository, InstrumentRepository

    as_of = date.fromisoformat(args.as_of)

    async for session in get_session():
        instrument_repo = InstrumentRepository(session)
        curve_repo = CurveRepository(session)

        # Get instrument
        instrument = await instrument_repo.get_by_isin(args.isin)
        if not instrument:
            print(f"Instrument {args.isin} not found", file=sys.stderr)
            sys.exit(1)

        # Get curve
        db_curve = await curve_repo.get_latest_curve(instrument.currency)
        if not db_curve:
            print(f"No curve found for {instrument.currency}", file=sys.stderr)
            sys.exit(1)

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
        cashflow_engine = CashflowEngine()
        pricing_engine = BondPricingEngine(cashflow_engine)
        result = pricing_engine.price_bond(instrument, curve, as_of)

        if args.json:
            data = {
                "isin": result.isin,
                "as_of": result.as_of.isoformat(),
                "clean_price": str(result.clean_price),
                "dirty_price": str(result.dirty_price),
                "accrued_interest": str(result.accrued_interest),
                "ytm": str(result.yield_to_maturity) if result.yield_to_maturity else None,
            }
            print(json.dumps(data, indent=2))
        else:
            print(f"Pricing Results for {result.isin}")
            print(f"As of: {result.as_of}")
            print("-" * 30)
            print(f"Clean Price:      {result.clean_price:>10.4f}")
            print(f"Accrued Interest: {result.accrued_interest:>10.4f}")
            print(f"Dirty Price:      {result.dirty_price:>10.4f}")
            if result.yield_to_maturity:
                print(f"YTM:              {float(result.yield_to_maturity) * 100:>9.4f}%")


async def cmd_pricing_risk(args):
    """Calculate risk metrics."""
    from bondfoundry.domain.entities import CurvePoint, YieldCurve
    from bondfoundry.engines import BondPricingEngine, BondRiskEngine, CashflowEngine
    from bondfoundry.repositories import CurveRepository, InstrumentRepository

    as_of = date.fromisoformat(args.as_of)
    position_size = Decimal(str(args.position))

    async for session in get_session():
        instrument_repo = InstrumentRepository(session)
        curve_repo = CurveRepository(session)

        instrument = await instrument_repo.get_by_isin(args.isin)
        if not instrument:
            print(f"Instrument {args.isin} not found", file=sys.stderr)
            sys.exit(1)

        db_curve = await curve_repo.get_latest_curve(instrument.currency)
        if not db_curve:
            print(f"No curve found for {instrument.currency}", file=sys.stderr)
            sys.exit(1)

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

        cashflow_engine = CashflowEngine()
        pricing_engine = BondPricingEngine(cashflow_engine)
        risk_engine = BondRiskEngine(pricing_engine, cashflow_engine)

        measures = risk_engine.calculate_risk_measures(instrument, curve, as_of, position_size)

        if args.json:
            data = {
                "isin": args.isin,
                "position_size": str(position_size),
                "dv01": str(measures.dv01),
                "duration": str(measures.duration),
                "convexity": str(measures.convexity) if measures.convexity else None,
            }
            print(json.dumps(data, indent=2))
        else:
            print(f"Risk Metrics for {args.isin}")
            print(f"Position Size: {position_size:,.0f}")
            print("-" * 30)
            print(f"DV01:       ${measures.dv01:>12,.2f}")
            print(f"Duration:   {measures.duration:>12.4f} years")
            if measures.convexity:
                print(f"Convexity:  {measures.convexity:>12.2f}")


async def cmd_reports_eod(args):
    """Run EOD valuation."""
    from bondfoundry.services import EODWorkflowService

    as_of = date.fromisoformat(args.as_of)

    async for session in get_session():
        service = EODWorkflowService(session)

        result = await service.run_eod_valuation(
            portfolio_id=args.portfolio,
            as_of=as_of,
            force_recalculate=args.force,
        )

        if args.json:
            data = {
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
            print(json.dumps(data, indent=2))
        else:
            print("EOD Valuation Results")
            print(f"Report ID: {result.report_id}")
            print(f"Portfolio: {result.portfolio_id}")
            print(f"As of: {result.as_of}")
            print("-" * 40)
            print(f"Status: {result.status}")
            print(f"Total Market Value: ${result.total_market_value:>15,.2f}")
            print(f"Total DV01:         ${result.total_dv01:>15,.2f}")
            print(
                f"Positions: {result.position_count} ({result.successful} successful, {result.failed} failed)"
            )
            if result.errors:
                print("\nErrors:")
                for err in result.errors:
                    print(f"  - {err}")


async def cmd_reports_scenario(args):
    """Run scenario analysis."""
    from bondfoundry.services import EODWorkflowService

    as_of = date.fromisoformat(args.as_of)

    async for session in get_session():
        service = EODWorkflowService(session)

        result = await service.run_scenario_analysis(
            portfolio_id=args.portfolio,
            as_of=as_of,
            shift_type=args.shift_type,
            magnitude_bp=args.magnitude,
        )

        if args.json:
            data = {
                "report_id": result.report_id,
                "portfolio_id": result.portfolio_id,
                "scenario_name": result.scenario_name,
                "base_value": str(result.base_value),
                "scenario_value": str(result.scenario_value),
                "total_pnl": str(result.total_pnl),
                "pnl_percent": str(result.pnl_percent),
            }
            print(json.dumps(data, indent=2))
        else:
            print("Scenario Analysis Results")
            print(f"Report ID: {result.report_id}")
            print(f"Scenario: {result.scenario_name}")
            print("-" * 40)
            print(f"Base Value:     ${result.base_value:>15,.2f}")
            print(f"Scenario Value: ${result.scenario_value:>15,.2f}")
            print(f"P&L:            ${result.total_pnl:>15,.2f}")
            print(f"P&L %:          {result.pnl_percent:>14.2f}%")


async def cmd_health(args):
    """Check system health."""
    import httpx

    url = f"{args.url}/health"
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            data = response.json()

            if args.json:
                print(json.dumps(data, indent=2))
            else:
                print(f"Status:  {data.get('status', 'unknown')}")
                print(f"Service: {data.get('service', 'unknown')}")
                print(f"Version: {data.get('version', 'unknown')}")
                if "checks" in data:
                    print("\nHealth Checks:")
                    for check, status in data["checks"].items():
                        print(f"  {check}: {status}")
    except Exception as e:
        print(f"Health check failed: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="BondFoundry CLI - Command-line interface for common operations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Instruments commands
    instruments_parser = subparsers.add_parser("instruments", help="Manage instruments")
    instruments_sub = instruments_parser.add_subparsers(dest="action")

    list_parser = instruments_sub.add_parser("list", help="List instruments")
    list_parser.add_argument("--currency", help="Filter by currency")
    list_parser.add_argument("--issuer", help="Filter by issuer")
    list_parser.add_argument("--limit", type=int, default=50, help="Max results")
    list_parser.add_argument("--json", action="store_true", help="Output as JSON")

    get_parser = instruments_sub.add_parser("get", help="Get instrument by ISIN")
    get_parser.add_argument("isin", help="Instrument ISIN")
    get_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # Curves commands
    curves_parser = subparsers.add_parser("curves", help="Manage yield curves")
    curves_sub = curves_parser.add_subparsers(dest="action")

    curves_list = curves_sub.add_parser("list", help="List curves")
    curves_list.add_argument("--currency", help="Filter by currency")
    curves_list.add_argument("--limit", type=int, default=20, help="Max results")
    curves_list.add_argument("--json", action="store_true", help="Output as JSON")

    curves_ingest = curves_sub.add_parser("ingest", help="Ingest curves")
    curves_ingest.add_argument("--currency", help="Currency code (or comma-separated list)")
    curves_ingest.add_argument("--date", help="Curve date (YYYY-MM-DD)")
    curves_ingest.add_argument(
        "--source", default="mock", choices=["ecb", "mock", "csv"], help="Data source"
    )
    curves_ingest.add_argument("--force", action="store_true", help="Force update")
    curves_ingest.add_argument("--batch", action="store_true", help="Batch mode")
    curves_ingest.add_argument("--json", action="store_true", help="Output as JSON")

    curves_show = curves_sub.add_parser("show", help="Show curve details")
    curves_show.add_argument("--id", type=int, help="Curve ID")
    curves_show.add_argument("--currency", help="Get latest for currency")
    curves_show.add_argument("--json", action="store_true", help="Output as JSON")

    # Pricing commands
    pricing_parser = subparsers.add_parser("pricing", help="Price bonds and calculate risk")
    pricing_sub = pricing_parser.add_subparsers(dest="action")

    price_parser = pricing_sub.add_parser("price", help="Price a bond")
    price_parser.add_argument("--isin", required=True, help="Bond ISIN")
    price_parser.add_argument("--as-of", required=True, help="Valuation date (YYYY-MM-DD)")
    price_parser.add_argument("--json", action="store_true", help="Output as JSON")

    risk_parser = pricing_sub.add_parser("risk", help="Calculate risk metrics")
    risk_parser.add_argument("--isin", required=True, help="Bond ISIN")
    risk_parser.add_argument("--as-of", required=True, help="Valuation date (YYYY-MM-DD)")
    risk_parser.add_argument("--position", type=float, default=1, help="Position size")
    risk_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # Reports commands
    reports_parser = subparsers.add_parser("reports", help="Run reports")
    reports_sub = reports_parser.add_subparsers(dest="action")

    eod_parser = reports_sub.add_parser("eod", help="Run EOD valuation")
    eod_parser.add_argument("--portfolio", required=True, help="Portfolio ID")
    eod_parser.add_argument("--as-of", required=True, help="Valuation date (YYYY-MM-DD)")
    eod_parser.add_argument("--force", action="store_true", help="Force recalculation")
    eod_parser.add_argument("--json", action="store_true", help="Output as JSON")

    scenario_parser = reports_sub.add_parser("scenario", help="Run scenario analysis")
    scenario_parser.add_argument("--portfolio", required=True, help="Portfolio ID")
    scenario_parser.add_argument("--as-of", required=True, help="Valuation date (YYYY-MM-DD)")
    scenario_parser.add_argument(
        "--shift-type", default="parallel", choices=["parallel", "twist", "butterfly"]
    )
    scenario_parser.add_argument("--magnitude", type=int, default=100, help="Shift magnitude in bp")
    scenario_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # Health command
    health_parser = subparsers.add_parser("health", help="Check system health")
    health_parser.add_argument("--url", default="http://localhost:8000", help="API URL")
    health_parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Route to command handlers
    if args.command == "instruments":
        if args.action == "list":
            asyncio.run(cmd_instruments_list(args))
        elif args.action == "get":
            asyncio.run(cmd_instruments_get(args))
        else:
            instruments_parser.print_help()
    elif args.command == "curves":
        if args.action == "list":
            asyncio.run(cmd_curves_list(args))
        elif args.action == "ingest":
            asyncio.run(cmd_curves_ingest(args))
        elif args.action == "show":
            asyncio.run(cmd_curves_show(args))
        else:
            curves_parser.print_help()
    elif args.command == "pricing":
        if args.action == "price":
            asyncio.run(cmd_pricing_price(args))
        elif args.action == "risk":
            asyncio.run(cmd_pricing_risk(args))
        else:
            pricing_parser.print_help()
    elif args.command == "reports":
        if args.action == "eod":
            asyncio.run(cmd_reports_eod(args))
        elif args.action == "scenario":
            asyncio.run(cmd_reports_scenario(args))
        else:
            reports_parser.print_help()
    elif args.command == "health":
        asyncio.run(cmd_health(args))


if __name__ == "__main__":
    main()

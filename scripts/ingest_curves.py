#!/usr/bin/env python3
"""CLI script to ingest yield curves.

Usage:
    # Ingest latest curves for default currencies (EUR, USD, GBP) using mock provider
    uv run python scripts/ingest_curves.py

    # Ingest specific currencies
    uv run python scripts/ingest_curves.py --currencies EUR USD

    # Ingest from ECB (EUR only)
    uv run python scripts/ingest_curves.py --source ecb --currencies EUR

    # Ingest specific date
    uv run python scripts/ingest_curves.py --date 2024-01-15

    # Force update existing curves
    uv run python scripts/ingest_curves.py --force

    # Check for stale curves
    uv run python scripts/ingest_curves.py --check-stale

    # Auto-refresh stale curves
    uv run python scripts/ingest_curves.py --check-stale --auto-refresh
"""

import argparse
import asyncio
import logging
import sys
from datetime import date
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from bondfoundry.database import get_db_session
from bondfoundry.services import MarketDataService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Ingest yield curves into BondFoundry",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        "--currencies",
        nargs="+",
        default=None,
        help="Currencies to ingest (default: EUR, USD, GBP)",
    )
    parser.add_argument(
        "--source",
        choices=["ecb", "mock"],
        default="mock",
        help="Data source provider (default: mock)",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Specific date to ingest (YYYY-MM-DD format)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force update existing curves",
    )
    parser.add_argument(
        "--check-stale",
        action="store_true",
        help="Check for stale curves instead of ingesting",
    )
    parser.add_argument(
        "--auto-refresh",
        action="store_true",
        help="Auto-refresh stale curves (use with --check-stale)",
    )
    parser.add_argument(
        "--max-age",
        type=int,
        default=1,
        help="Maximum age in days for stale check (default: 1)",
    )

    args = parser.parse_args()

    # Parse date if provided
    curve_date = date.fromisoformat(args.date) if args.date else None

    async for session in get_db_session():
        service = MarketDataService(session, default_source=args.source)

        if args.check_stale:
            # Check for stale curves
            print(f"\nChecking for stale curves (max age: {args.max_age} days)...")
            stale = await service.check_stale_curves(
                max_age_days=args.max_age,
                currencies=args.currencies,
            )

            if stale:
                print(f"Found {len(stale)} stale/missing curves: {', '.join(stale)}")

                if args.auto_refresh:
                    print("\nAuto-refreshing stale curves...")
                    result = await service.ingest_batch(
                        currencies=stale,
                        source=args.source,
                        force_update=True,
                    )
                    print(f"Refreshed: {result.successful}/{result.total_attempted}")
            else:
                print("All curves are up to date!")

        else:
            # Regular ingestion
            print(f"\nIngesting curves from {args.source}...")
            print(f"Currencies: {args.currencies or 'default (EUR, USD, GBP)'}")
            if curve_date:
                print(f"Date: {curve_date}")
            print(f"Force update: {args.force}")
            print()

            result = await service.ingest_batch(
                currencies=args.currencies,
                curve_date=curve_date,
                source=args.source,
                force_update=args.force,
            )

            print(f"\n{'=' * 50}")
            print("Ingestion Results:")
            print(f"{'=' * 50}")
            print(f"Total attempted: {result.total_attempted}")
            print(f"Successful: {result.successful}")
            print(f"Failed: {result.failed}")
            print(f"Success rate: {result.success_rate:.1f}%")
            print()

            for r in result.results:
                status = "✓" if r.success else "✗"
                print(f"  {status} {r.currency}: {r.message}")
                if r.error:
                    print(f"      Error: {r.error}")

        print()


if __name__ == "__main__":
    asyncio.run(main())

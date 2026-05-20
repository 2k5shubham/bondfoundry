#!/usr/bin/env python3
"""Load demo data into BondFoundry."""

import asyncio
import csv
import sys
from pathlib import Path
from typing import List, Dict, Any

import yaml

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from bondfoundry.database import get_db_session
from bondfoundry.repositories import InstrumentRepository, TradeRepository, PositionRepository
from bondfoundry.schemas import InstrumentCreate, TradeCreate
from bondfoundry.models.instrument import CouponFrequency, DayCountConvention
from bondfoundry.models.trade import TradeSide, TradeSource


async def load_instruments(file_path: Path) -> int:
    """Load instruments from YAML file."""
    
    print(f"Loading instruments from {file_path}...")
    
    with open(file_path, 'r') as f:
        data = yaml.safe_load(f)
    
    instruments = data.get('instruments', [])
    created_count = 0
    
    async for session in get_db_session():
        repo = InstrumentRepository(session)
        
        for instrument_data in instruments:
            try:
                # Convert string enums to enum types
                instrument_data['frequency'] = CouponFrequency(instrument_data['frequency'])
                instrument_data['day_count'] = DayCountConvention(instrument_data['day_count'])
                
                # Check if exists
                existing = await repo.get_by_isin(instrument_data['isin'])
                if existing:
                    print(f"  Instrument {instrument_data['isin']} already exists, skipping...")
                    continue
                
                # Create instrument
                instrument = await repo.create(**instrument_data)
                print(f"  Created instrument: {instrument.isin} - {instrument.issuer}")
                created_count += 1
                
            except Exception as e:
                print(f"  Error creating instrument {instrument_data.get('isin', 'unknown')}: {e}")
    
    print(f"Loaded {created_count} instruments")
    return created_count


async def load_trades(file_path: Path) -> int:
    """Load trades from CSV file."""
    
    print(f"Loading trades from {file_path}...")
    
    created_count = 0
    
    async for session in get_db_session():
        trade_repo = TradeRepository(session)
        instrument_repo = InstrumentRepository(session)
        position_repo = PositionRepository(session)
        
        with open(file_path, 'r') as f:
            reader = csv.DictReader(f)
            
            for row_num, row in enumerate(reader, 1):
                try:
                    # Convert CSV data to proper types
                    trade_data = {
                        'portfolio_id': row['portfolio_id'],
                        'isin': row['isin'],
                        'trade_date': row['trade_date'],
                        'settle_date': row['settle_date'],
                        'side': TradeSide(row['side'].upper()),
                        'quantity': float(row['quantity']),
                        'price': float(row['price']),
                        'currency': row['currency'],
                        'counterparty': row['counterparty'] if row['counterparty'] else None,
                        'source': TradeSource.CSV
                    }
                    
                    # Validate instrument exists
                    instrument = await instrument_repo.get_by_isin(trade_data['isin'])
                    if not instrument:
                        print(f"  Row {row_num}: Instrument {trade_data['isin']} not found, skipping...")
                        continue
                    
                    # Create trade
                    trade = await trade_repo.create(**trade_data)
                    print(f"  Created trade: {trade.portfolio_id} {trade.side.value} {trade.quantity} {trade.isin}")
                    
                    # Update position (simplified)
                    await _update_position_for_trade(trade, position_repo, trade_repo)
                    
                    created_count += 1
                    
                except Exception as e:
                    print(f"  Error creating trade on row {row_num}: {e}")
    
    print(f"Loaded {created_count} trades")
    return created_count


async def _update_position_for_trade(trade, position_repo, trade_repo):
    """Update position for a trade."""
    
    from datetime import datetime
    
    # Get all trades for this portfolio/ISIN up to trade date
    trades = await trade_repo.get_for_position_calculation(
        trade.portfolio_id,
        trade.isin,
        trade.trade_date
    )
    
    # Calculate net quantity
    net_quantity = sum(t.signed_quantity for t in trades)
    
    # Calculate weighted average cost for buys
    buy_trades = [t for t in trades if t.side.value == "BUY"]
    if buy_trades:
        total_cost = sum(t.quantity * t.price for t in buy_trades)
        total_quantity = sum(t.quantity for t in buy_trades)
        cost_basis = total_cost / total_quantity if total_quantity > 0 else None
    else:
        cost_basis = None
    
    # Upsert position
    await position_repo.upsert_position(
        portfolio_id=trade.portfolio_id,
        isin=trade.isin,
        as_of=trade.trade_date,
        quantity=net_quantity,
        cost_basis=cost_basis
    )


async def main():
    """Load all demo data."""
    
    print("Loading BondFoundry demo data...")
    
    # Get paths to data files
    data_dir = Path(__file__).parent.parent / "examples" / "data"
    instruments_file = data_dir / "demo_instruments.yaml"
    trades_file = data_dir / "demo_trades.csv"
    
    # Load instruments first
    if instruments_file.exists():
        instruments_count = await load_instruments(instruments_file)
    else:
        print(f"Instruments file not found: {instruments_file}")
        instruments_count = 0
    
    # Load trades
    if trades_file.exists():
        trades_count = await load_trades(trades_file)
    else:
        print(f"Trades file not found: {trades_file}")
        trades_count = 0
    
    print(f"\nDemo data loading complete!")
    print(f"  Instruments: {instruments_count}")
    print(f"  Trades: {trades_count}")
    
    print(f"\nYou can now:")
    print(f"  - Start the API: uv run uvicorn bondfoundry.main:app --reload")
    print(f"  - Visit docs: http://localhost:8000/docs")
    print(f"  - Check health: http://localhost:8000/health")


if __name__ == "__main__":
    asyncio.run(main())

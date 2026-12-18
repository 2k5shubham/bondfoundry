# EOD Operations Runbook

This runbook documents operational procedures for running End-of-Day (EOD) valuations and scenario analysis in BondFoundry.

## Overview

The EOD workflow performs daily portfolio valuations, calculating:
- Market values for all positions
- Risk metrics (DV01, duration)
- Scenario P&L for various yield curve shifts

## Prerequisites

Before running EOD:
1. Yield curves must be ingested for all currencies in the portfolio
2. Position data must be up-to-date
3. Instrument reference data must exist for all ISINs

## Running EOD Valuation

### Via API (Synchronous)

```bash
# Run EOD for a single portfolio
curl -X POST http://localhost:8000/api/v1/reports/eod \
  -H "Content-Type: application/json" \
  -d '{
    "portfolio_id": "PORTFOLIO_001",
    "as_of": "2024-01-15",
    "force_recalculate": false
  }'
```

Response:
```json
{
  "report_id": 123,
  "portfolio_id": "PORTFOLIO_001",
  "as_of": "2024-01-15",
  "status": "completed",
  "total_market_value": "100000000.00",
  "total_dv01": "8500.0000",
  "position_count": 50,
  "successful": 50,
  "failed": 0,
  "errors": []
}
```

### Via Worker (Asynchronous)

For large portfolios or batch processing, use worker tasks:

```python
from bondfoundry.workers import run_eod_task, run_batch_eod_task

# Single portfolio
run_eod_task.send("PORTFOLIO_001", "2024-01-15")

# Multiple portfolios
run_batch_eod_task.send(
    ["PORTFOLIO_001", "PORTFOLIO_002", "PORTFOLIO_003"],
    "2024-01-15",
    force_recalculate=True
)
```

## Running Scenario Analysis

### Parallel Shift

```bash
curl -X POST http://localhost:8000/api/v1/reports/scenario \
  -H "Content-Type: application/json" \
  -d '{
    "portfolio_id": "PORTFOLIO_001",
    "as_of": "2024-01-15",
    "shift_type": "parallel",
    "magnitude_bp": 100
  }'
```

### Shift Ladder

Run multiple scenarios at once:

```bash
curl -X POST http://localhost:8000/api/v1/reports/shift-ladder \
  -H "Content-Type: application/json" \
  -d '{
    "portfolio_id": "PORTFOLIO_001",
    "as_of": "2024-01-15",
    "shifts_bp": [-100, -50, -25, 25, 50, 100]
  }'
```

## Monitoring and Troubleshooting

### Checking Report Status

```bash
# Get specific report
curl http://localhost:8000/api/v1/reports/123

# List recent reports
curl "http://localhost:8000/api/v1/reports/?portfolio_id=PORTFOLIO_001&limit=10"

# Get latest EOD for portfolio
curl "http://localhost:8000/api/v1/reports/portfolio/PORTFOLIO_001/latest?report_type=eod"
```

### Common Issues

#### No Curve Found

**Error:** `No curve found for currency USD`

**Resolution:**
1. Check if curves exist: `GET /api/v1/curves/?currency=USD`
2. Ingest curves if missing:
   ```bash
   curl -X POST http://localhost:8000/api/v1/curves/ingest \
     -H "Content-Type: application/json" \
     -d '{"currency": "USD", "source": "mock"}'
   ```

#### Instrument Not Found

**Error:** `Instrument US912828XG55 not found`

**Resolution:**
1. Verify instrument exists: `GET /api/v1/instruments/US912828XG55`
2. Create instrument if missing via POST to `/api/v1/instruments/`

#### Position Data Missing

**Error:** `No active positions found`

**Resolution:**
1. Check positions for date: `GET /api/v1/positions/?portfolio_id=XXX&as_of=2024-01-15`
2. Ensure trades have been booked and positions aggregated

### Failed Valuations

If some positions fail to value:

1. Check the `errors` array in the EOD response
2. Common causes:
   - Missing curve for currency
   - Instrument data incomplete
   - Bond already matured

### Stale Data

If market values seem incorrect:

1. Verify curve dates: `GET /api/v1/curves/latest/USD`
2. Re-ingest curves with `force_update: true`
3. Re-run EOD with `force_recalculate: true`

## Scheduled Operations

### Daily EOD Schedule

Recommended schedule for production:

1. **17:00** - Ingest latest curves
   ```
   ingest_curves_task.send(["USD", "EUR", "GBP"], "ecb")
   ```

2. **17:30** - Run EOD valuations
   ```
   run_batch_eod_task.send(portfolio_ids, today)
   ```

3. **18:00** - Run standard scenarios
   ```
   run_shift_ladder_task.send(portfolio_id, today)
   ```

### Cron Job Examples

```bash
# Curve ingestion (17:00 daily)
0 17 * * * curl -X POST http://localhost:8000/api/v1/curves/ingest-batch

# EOD valuation (17:30 daily)
30 17 * * * python -c "from bondfoundry.workers import run_batch_eod_task; run_batch_eod_task.send(['PORTFOLIO_001'], '$(date +%Y-%m-%d)')"
```

## Performance Tuning

### Large Portfolios

For portfolios with 1000+ positions:

1. Use async worker tasks instead of sync API
2. Consider splitting into sub-portfolios
3. Monitor worker memory usage

### Batch Processing

When running EOD for many portfolios:

1. Use `run_batch_eod_task` to process in parallel
2. Monitor Redis queue depth
3. Scale worker instances as needed

## Data Retention

Reports are retained indefinitely by default. To clean up old reports:

```sql
-- Delete reports older than 30 days
DELETE FROM report_items WHERE report_id IN (
  SELECT id FROM reports WHERE created_at < NOW() - INTERVAL '30 days'
);
DELETE FROM reports WHERE created_at < NOW() - INTERVAL '30 days';
```

## Rollback Procedures

If an EOD run produces incorrect results:

1. Identify affected reports by date range
2. Fix underlying data (curves, instruments)
3. Re-run EOD with `force_recalculate: true`. The new report is the latest one for that
   portfolio and date, so it supersedes the incorrect one. The REST API has no delete
   route for reports; remove old rows with the retention SQL above if you need to.

## Alerts and Notifications

Configure alerts for:

1. **EOD failures** - Any portfolio with failed positions
2. **Missing curves** - Currencies without fresh curves
3. **Large P&L moves** - Scenario P&L exceeding thresholds

Example alert conditions:
- `failed > 0` in EOD response
- `total_pnl` magnitude > 5% of `base_value`
- Report status = "failed"

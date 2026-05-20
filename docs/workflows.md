# Workflows

This guide explains the primary operational workflows implemented in BondFoundry. Each section covers the trigger, steps, and outputs, helping contributors reason about orchestration and testing.

## 1. Trade Ingestion
**Triggers:**
- REST `POST /trades`
- CSV upload `POST /trades/upload-csv`
- Queue consumer receiving trade events

**Steps:**
1. Validate payload with Pydantic schemas (side, quantity, ISIN, portfolio, dates).
2. Persist trade rows to Postgres.
3. Emit an event/enqueue job to recompute positions or flag EOD recalculation.
4. Optionally update intraday positions immediately for low-latency views.

**Outputs:**
- New trade records.
- Position delta jobs queued.
- Audit logs referencing ingestion source.

## 2. Position Aggregation
**Trigger:** Trade ingestion event or scheduled EOD run.

**Steps:**
1. Fetch trades for `(portfolio, isin)` up to the `as_of` date.
2. Sum signed quantities and compute net position.
3. Store/update `Position` rows with quantity and optional cost basis.

**Outputs:**
- Updated `positions` table for target portfolios.
- Metrics used downstream by pricing/risk jobs.

## 3. End-of-Day (EOD) Risk
**Trigger:** API call `POST /jobs/eod` or scheduled cron.

**Steps:**
1. API enqueues `run_eod(portfolio_id, as_of)`.
2. Worker pulls job, loads positions and latest market data (curves, instrument details).
3. For each position:
   - Build cashflows from instrument definition.
   - Interpolate yield curve and price the bond (clean, dirty, accrued interest).
   - Compute DV01/duration.
4. Aggregate totals (market value, DV01) and persist report plus per-instrument entries.
5. Update job status to `completed` or `failed` with diagnostics.

**Outputs:**
- `reports` row of type `eod`.
- `report_items` rows per instrument.
- Job log containing runtime and potential warnings (e.g., missing curve data).

## 4. Scenario Analysis
**Trigger:** `POST /scenarios/parallel-shift` or similar API requests.

**Steps:**
1. Validate scenario spec (shift magnitude/direction, curve bucket, optional custom shocks).
2. Duplicate base curve and apply transformation (parallel shift, steepener, etc.).
3. Reprice affected positions with shifted curve.
4. Compute P&L deltas relative to base case; persist in `reports` table as `scenario` type.

**Outputs:**
- Scenario report with aggregated P&L and per-instrument breakdown.
- Traceable job metadata for reproducibility.

## 5. Market Data Ingestion
**Trigger:** Scheduler (cron, APScheduler) or manual API call `POST /curves/ingest`.

**Steps:**
1. Resolve provider implementation based on request (e.g., `ecb`, `ust`, `static_csv`).
2. Fetch raw data (HTTP, file, cached payload).
3. Parse into normalized curve points.
4. Store `Curve` header + `CurvePoint` rows for specified date/currency.
5. Optionally trigger downstream pricing recalculations or cache invalidations.

**Outputs:**
- Fresh curve entries ready for pricing.
- Provider diagnostics captured for data-quality monitoring.

## 6. Reporting Consumption
**Trigger:** REST `GET /reports/eod` or UI dashboard polling.

**Steps:**
1. Query `reports`/`report_items` for requested portfolio/date.
2. Return serialized JSON with totals, per-instrument metrics, and metadata (job ID, run timestamp).
3. UI renders tables/graphs; notebooks consume same API for reproducible analytics.

**Outputs:**
- Client-visible risk summaries.
- Consistent API contract powering UI/notebooks.

## 7. Developer Workflow
**Trigger:** Contributor pulls repo or opens PR.

**Steps:**
1. Use `docker compose up` for infra deps (Postgres, Redis).
2. Run `uv/poetry install` and `pre-commit install`.
3. Implement feature, adding tests in `tests/unit`, `tests/integration`, or `tests/api`.
4. Execute `pytest`, `mypy`, `ruff` locally.
5. Update docs/CHANGELOG as needed, open PR.

**Outputs:**
- Consistent contributor experience.
- CI-ready branches with proper documentation hooks.

---
description: Database conventions — Decimal precision, tenant filters, FK rules.
---

# Database conventions

- **Decimal everywhere.** `Numeric(20,4)` for money (notional, materiality), `Numeric(15,2)` for quantity, `Numeric(10,4)` for prices. Never `REAL` or `DOUBLE PRECISION` for money.
- **Tenant filter or die.** Every domain-table read goes through `BaseRepository.scope_query(tenant_id=..., portfolio_ids=...)`. A `select(Trade)` without that wrapper is a bug.
- **FKs to `portfolios.id`.** Trade/position/report `portfolio_id` columns FK to `portfolios.id`. Backfill orphans before adding the FK in a migration.
- **Indexes on (tenant_id, ts DESC).** The audit + trade feed are tenant-scoped time-ordered queries; index accordingly.
- **JSONB for opaque payloads.** Tool args, results, and envelope shapes live in JSONB. Don't try to model them relationally — they evolve.
- **Alembic migrations are non-skippable.** Every schema change is a migration; downgrade paths are provided for the previous minor only.

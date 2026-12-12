"""Add bloomberg + refinitiv to the curvesource enum.

Revision ID: 010_curve_source_vendors
Revises: 009_policy_overrides_history
Create Date: 2026-12-12

The CurveSource model gained BLOOMBERG and REFINITIV with the vendor
curve adapters, but the Postgres enum created in 001 was never extended,
so persisting a vendor curve failed with "invalid input value for enum".
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "010_curve_source_vendors"
down_revision: str | None = "009_policy_overrides_history"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TYPE curvesource ADD VALUE IF NOT EXISTS 'bloomberg';")
    op.execute("ALTER TYPE curvesource ADD VALUE IF NOT EXISTS 'refinitiv';")


def downgrade() -> None:
    # Postgres cannot drop enum values; leaving them is harmless.
    pass

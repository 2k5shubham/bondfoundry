"""Scope positions unique constraint by tenant_id.

Revision ID: 012_position_tenant_unique
Revises: 011_curve_conventions
Create Date: 2026-12-17
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "012_position_tenant_unique"
down_revision: str | None = "011_curve_conventions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("uq_positions_portfolio_isin_date", "positions", type_="unique")
    op.create_unique_constraint(
        "uq_positions_tenant_portfolio_isin_date",
        "positions",
        ["tenant_id", "portfolio_id", "isin", "as_of"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_positions_tenant_portfolio_isin_date", "positions", type_="unique")
    op.create_unique_constraint(
        "uq_positions_portfolio_isin_date",
        "positions",
        ["portfolio_id", "isin", "as_of"],
    )

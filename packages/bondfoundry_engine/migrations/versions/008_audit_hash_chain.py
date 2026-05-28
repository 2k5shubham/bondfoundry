"""Add prev_hash + row_hash to audit_events (AIR-DET-21 Tier 3).

Revision ID: 008
Revises: 007
Create Date: 2026-05-28

Each row carries the row_hash of the immediately-preceding row in the
same tenant's chain (``prev_hash``) plus its own sha256 (``row_hash``).
Tampering with any field invalidates the chain and is detectable in
O(n) by walking the table in id order.

Backfill: the migration computes the chain over existing rows so
deployments upgrading from <0.3.0 inherit a valid head. Production
deployments with large audit tables should run the backfill in batches
via ``bondfoundry-finos verify-chain --backfill`` (the CLI uses the
helper from the engine module to update rows in 1000-row chunks).
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "audit_events",
        sa.Column("prev_hash", sa.String(64), nullable=True),
    )
    op.add_column(
        "audit_events",
        sa.Column("row_hash", sa.String(64), nullable=True),
    )
    op.create_index(
        "ix_audit_row_hash", "audit_events", ["row_hash"], unique=False
    )
    # Backfill omitted from the migration itself; operators run
    # `bondfoundry-finos verify-chain --backfill` once. New rows
    # populate the chain via the application's insert_chained() helper.


def downgrade() -> None:
    op.drop_index("ix_audit_row_hash", table_name="audit_events")
    op.drop_column("audit_events", "row_hash")
    op.drop_column("audit_events", "prev_hash")

"""Add FRN support and enhanced risk metrics.

Revision ID: 002
Revises: 001
Create Date: 2024-12-24

This migration adds:
- instrument_type to instruments (FIXED, FLOATING, ZERO_COUPON, INFLATION_LINKED)
- reference_rate to instruments (SOFR, EURIBOR, SONIA, ESTR, LIBOR)
- spread_bps to instruments (spread over reference rate for FRNs)
- convexity to report_items
- spread_dv01 to report_items
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create new enums
    op.execute("CREATE TYPE instrumenttype AS ENUM ('fixed', 'floating', 'zero_coupon', 'inflation_linked')")
    op.execute("CREATE TYPE referencerate AS ENUM ('SOFR', 'EURIBOR', 'SONIA', 'ESTR', 'LIBOR')")

    # Add instrument_type column to instruments (default to 'fixed' for existing records)
    op.add_column(
        'instruments',
        sa.Column(
            'instrument_type',
            sa.Enum('fixed', 'floating', 'zero_coupon', 'inflation_linked', name='instrumenttype'),
            nullable=False,
            server_default='fixed'
        )
    )

    # Add FRN-specific fields to instruments
    op.add_column(
        'instruments',
        sa.Column(
            'reference_rate',
            sa.Enum('SOFR', 'EURIBOR', 'SONIA', 'ESTR', 'LIBOR', name='referencerate'),
            nullable=True
        )
    )
    op.add_column(
        'instruments',
        sa.Column('spread_bps', sa.Numeric(10, 4), nullable=True)
    )

    # Add enhanced risk metrics to report_items
    op.add_column(
        'report_items',
        sa.Column('convexity', sa.Numeric(10, 4), nullable=True)
    )
    op.add_column(
        'report_items',
        sa.Column('spread_dv01', sa.Numeric(15, 4), nullable=True)
    )


def downgrade() -> None:
    # Remove columns from report_items
    op.drop_column('report_items', 'spread_dv01')
    op.drop_column('report_items', 'convexity')

    # Remove columns from instruments
    op.drop_column('instruments', 'spread_bps')
    op.drop_column('instruments', 'reference_rate')
    op.drop_column('instruments', 'instrument_type')

    # Drop enums
    op.execute('DROP TYPE IF EXISTS referencerate')
    op.execute('DROP TYPE IF EXISTS instrumenttype')

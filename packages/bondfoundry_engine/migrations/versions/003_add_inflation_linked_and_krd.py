"""Add inflation-linked bond support and key rate durations.

Revision ID: 003
Revises: 002
Create Date: 2024-12-24

This migration adds:
- inflation_index to instruments (CPI-U, HICP, RPI, CPI-UK)
- base_cpi to instruments (base CPI at issuance)
- index_lag_months to instruments (lag for inflation index)
- deflation_floor to instruments (floor for principal)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '003'
down_revision: Union[str, None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create inflation index enum
    op.execute("CREATE TYPE inflationindex AS ENUM ('CPI-U', 'HICP', 'RPI', 'CPI-UK')")

    # Add inflation-linked bond fields to instruments
    op.add_column(
        'instruments',
        sa.Column(
            'inflation_index',
            sa.Enum('CPI-U', 'HICP', 'RPI', 'CPI-UK', name='inflationindex'),
            nullable=True
        )
    )
    op.add_column(
        'instruments',
        sa.Column('base_cpi', sa.Numeric(10, 4), nullable=True)
    )
    op.add_column(
        'instruments',
        sa.Column('index_lag_months', sa.Integer(), nullable=True)
    )
    op.add_column(
        'instruments',
        sa.Column('deflation_floor', sa.Boolean(), nullable=False, server_default='true')
    )


def downgrade() -> None:
    # Remove inflation-linked columns from instruments
    op.drop_column('instruments', 'deflation_floor')
    op.drop_column('instruments', 'index_lag_months')
    op.drop_column('instruments', 'base_cpi')
    op.drop_column('instruments', 'inflation_index')

    # Drop enum
    op.execute('DROP TYPE IF EXISTS inflationindex')

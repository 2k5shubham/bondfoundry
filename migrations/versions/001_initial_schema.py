"""Initial schema for BondFoundry.

Revision ID: 001
Revises:
Create Date: 2024-12-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create instruments table
    op.create_table(
        'instruments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('isin', sa.String(12), nullable=False),
        sa.Column('issuer', sa.String(255), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False),
        sa.Column('coupon', sa.Numeric(10, 6), nullable=False),
        sa.Column('frequency', sa.Enum('ANNUAL', 'SEMIANNUAL', 'QUARTERLY', 'MONTHLY', name='couponfrequency'), nullable=False),
        sa.Column('day_count', sa.Enum('ACT_ACT', 'ACT_360', 'ACT_365', 'THIRTY_E_360', 'THIRTY_360', name='daycountconvention'), nullable=False),
        sa.Column('issue_date', sa.Date(), nullable=False),
        sa.Column('maturity_date', sa.Date(), nullable=False),
        sa.Column('face_value', sa.Numeric(15, 2), nullable=False, server_default='100'),
        sa.Column('calendar', sa.String(50), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('isin')
    )
    op.create_index('ix_instruments_isin', 'instruments', ['isin'])

    # Create jobs table (needed before reports due to FK)
    op.create_table(
        'jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('type', sa.Enum('RUN_EOD', 'RUN_SCENARIO', 'INGEST_CURVE', 'UPDATE_POSITIONS', name='jobtype'), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED', name='jobstatus'), nullable=False, server_default='PENDING'),
        sa.Column('payload', sa.JSON(), nullable=True),
        sa.Column('result', sa.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('worker_id', sa.String(100), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_jobs_type', 'jobs', ['type'])
    op.create_index('ix_jobs_status', 'jobs', ['status'])

    # Create trades table
    op.create_table(
        'trades',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('portfolio_id', sa.String(50), nullable=False),
        sa.Column('isin', sa.String(12), nullable=False),
        sa.Column('trade_date', sa.Date(), nullable=False),
        sa.Column('settle_date', sa.Date(), nullable=False),
        sa.Column('side', sa.Enum('BUY', 'SELL', name='tradeside'), nullable=False),
        sa.Column('quantity', sa.Numeric(15, 2), nullable=False),
        sa.Column('price', sa.Numeric(10, 4), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False),
        sa.Column('counterparty', sa.String(100), nullable=True),
        sa.Column('source', sa.Enum('api', 'csv', 'queue', 'manual', name='tradesource'), nullable=False, server_default='api'),
        sa.ForeignKeyConstraint(['isin'], ['instruments.isin'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_trades_portfolio_id', 'trades', ['portfolio_id'])
    op.create_index('ix_trades_isin', 'trades', ['isin'])

    # Create positions table
    op.create_table(
        'positions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('portfolio_id', sa.String(50), nullable=False),
        sa.Column('isin', sa.String(12), nullable=False),
        sa.Column('as_of', sa.Date(), nullable=False),
        sa.Column('quantity', sa.Numeric(15, 2), nullable=False),
        sa.Column('cost_basis', sa.Numeric(15, 4), nullable=True),
        sa.ForeignKeyConstraint(['isin'], ['instruments.isin'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('portfolio_id', 'isin', 'as_of', name='uq_positions_portfolio_isin_date')
    )
    op.create_index('ix_positions_portfolio_id', 'positions', ['portfolio_id'])
    op.create_index('ix_positions_isin', 'positions', ['isin'])
    op.create_index('ix_positions_as_of', 'positions', ['as_of'])

    # Create curves table
    op.create_table(
        'curves',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False),
        sa.Column('type', sa.Enum('PAR', 'ZERO', 'SPOT', 'FORWARD', name='curvetype'), nullable=False),
        sa.Column('source', sa.Enum('ecb', 'ust', 'static_csv', 'mock', name='curvesource'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('date', 'currency', 'type', 'source', name='uq_curves_date_currency_type_source')
    )
    op.create_index('ix_curves_date', 'curves', ['date'])
    op.create_index('ix_curves_currency', 'curves', ['currency'])

    # Create curve_points table
    op.create_table(
        'curve_points',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('curve_id', sa.Integer(), nullable=False),
        sa.Column('term', sa.Numeric(10, 4), nullable=False),
        sa.Column('maturity_date', sa.Date(), nullable=False),
        sa.Column('rate', sa.Numeric(10, 6), nullable=False),
        sa.ForeignKeyConstraint(['curve_id'], ['curves.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('curve_id', 'term', name='uq_curve_points_curve_term')
    )
    op.create_index('ix_curve_points_curve_id', 'curve_points', ['curve_id'])

    # Create reports table
    op.create_table(
        'reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('portfolio_id', sa.String(50), nullable=False),
        sa.Column('as_of', sa.Date(), nullable=False),
        sa.Column('type', sa.Enum('eod', 'scenario', 'intraday', name='reporttype'), nullable=False),
        sa.Column('status', sa.Enum('pending', 'running', 'completed', 'failed', name='reportstatus'), nullable=False, server_default='pending'),
        sa.Column('payload', sa.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('job_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_reports_portfolio_id', 'reports', ['portfolio_id'])
    op.create_index('ix_reports_as_of', 'reports', ['as_of'])
    op.create_index('ix_reports_job_id', 'reports', ['job_id'])

    # Create report_items table
    op.create_table(
        'report_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('report_id', sa.Integer(), nullable=False),
        sa.Column('isin', sa.String(12), nullable=False),
        sa.Column('quantity', sa.Numeric(15, 2), nullable=False),
        sa.Column('clean_price', sa.Numeric(10, 4), nullable=True),
        sa.Column('dirty_price', sa.Numeric(10, 4), nullable=True),
        sa.Column('accrued_interest', sa.Numeric(10, 4), nullable=True),
        sa.Column('market_value', sa.Numeric(15, 2), nullable=True),
        sa.Column('dv01', sa.Numeric(15, 4), nullable=True),
        sa.Column('duration', sa.Numeric(10, 4), nullable=True),
        sa.ForeignKeyConstraint(['isin'], ['instruments.isin'], ),
        sa.ForeignKeyConstraint(['report_id'], ['reports.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_report_items_report_id', 'report_items', ['report_id'])
    op.create_index('ix_report_items_isin', 'report_items', ['isin'])


def downgrade() -> None:
    op.drop_table('report_items')
    op.drop_table('reports')
    op.drop_table('curve_points')
    op.drop_table('curves')
    op.drop_table('positions')
    op.drop_table('trades')
    op.drop_table('jobs')
    op.drop_table('instruments')

    # Drop enums
    op.execute('DROP TYPE IF EXISTS reportstatus')
    op.execute('DROP TYPE IF EXISTS reporttype')
    op.execute('DROP TYPE IF EXISTS curvesource')
    op.execute('DROP TYPE IF EXISTS curvetype')
    op.execute('DROP TYPE IF EXISTS tradesource')
    op.execute('DROP TYPE IF EXISTS tradeside')
    op.execute('DROP TYPE IF EXISTS jobstatus')
    op.execute('DROP TYPE IF EXISTS jobtype')
    op.execute('DROP TYPE IF EXISTS daycountconvention')
    op.execute('DROP TYPE IF EXISTS couponfrequency')

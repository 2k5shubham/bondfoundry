"""Per-portfolio policy-override history (append-only).

Revision ID: 009_policy_overrides_history
Revises: 008_audit_hash_chain
Create Date: 2026-05-28 12:00:00

Closes the audit gap for ``update_portfolio_policy`` — every successful
edit lands here with the dual-approver IDs, the verbatim diff, and the
rationale. The table is append-only via a trigger that mirrors the
``audit_events`` protection, so a manager who later regrets a change
can't quietly delete the history row.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision = "009_policy_overrides_history"
down_revision = "008_audit_hash_chain"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "policy_overrides_history",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("tenant_id", sa.String(64), nullable=False, index=True),
        sa.Column("portfolio_id", sa.String(128), nullable=False, index=True),
        sa.Column("approver_a_id", sa.String(128), nullable=False),
        sa.Column("approver_b_id", sa.String(128), nullable=False),
        sa.Column("rationale", sa.Text, nullable=False),
        sa.Column("citations", JSONB, nullable=False, server_default="[]"),
        sa.Column("policy_before", JSONB, nullable=False),
        sa.Column("policy_after", JSONB, nullable=False),
        sa.Column("diff_summary", sa.Text, nullable=True),
        sa.Column("framework_ref", JSONB, nullable=False, server_default="{}"),
        sa.CheckConstraint(
            "approver_a_id <> approver_b_id",
            name="policy_overrides_history_distinct_approvers",
        ),
    )
    op.execute("""
    CREATE OR REPLACE FUNCTION policy_overrides_history_append_only()
    RETURNS TRIGGER AS $$
    BEGIN
      RAISE EXCEPTION 'policy_overrides_history is append-only (op=%, row=%)',
        TG_OP, OLD.id USING ERRCODE = '42501';
    END;
    $$ LANGUAGE plpgsql;
    """)
    op.execute("""
    CREATE TRIGGER policy_overrides_history_no_update
      BEFORE UPDATE ON policy_overrides_history
      FOR EACH ROW EXECUTE FUNCTION policy_overrides_history_append_only();
    """)
    op.execute("""
    CREATE TRIGGER policy_overrides_history_no_delete
      BEFORE DELETE ON policy_overrides_history
      FOR EACH ROW EXECUTE FUNCTION policy_overrides_history_append_only();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS policy_overrides_history_no_update ON policy_overrides_history")
    op.execute("DROP TRIGGER IF EXISTS policy_overrides_history_no_delete ON policy_overrides_history")
    op.execute("DROP FUNCTION IF EXISTS policy_overrides_history_append_only()")
    op.drop_table("policy_overrides_history")

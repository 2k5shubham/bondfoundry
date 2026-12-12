"""Multi-tenancy + actor identity + portfolio ACL + append-only audit log.

Revision ID: 004
Revises: 003
Create Date: 2026-05-27

Adds the governance backbone:

- ``tenants`` — top of the multi-tenant tree
- ``actors`` — human/llm/engine identities; FK target for every audit row
- ``portfolios`` — tenant-scoped namespaces for trades/positions/reports
- ``actor_portfolio_access`` — explicit per-actor portfolio role
- ``portfolio_policies`` — per-portfolio materiality / rationale / LLM blocks
- ``audit_events`` — append-only via BEFORE UPDATE / BEFORE DELETE triggers

Backfills existing trades/positions/reports rows with a default ``demo``
tenant and ``demo:treasury`` portfolio so existing data continues to
read after the migration. Greenfield deployments skip the backfill —
no rows exist to update.
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- Tenants -----------------------------------------------------
    op.create_table(
        "tenants",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # --- Actors ------------------------------------------------------
    actor_kind = postgresql.ENUM(
        "human", "llm", "engine", name="actorkind", create_type=False
    )
    actor_kind.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "actors",
        sa.Column("id", sa.String(200), primary_key=True),
        sa.Column("kind", actor_kind, nullable=False),
        sa.Column("display_name", sa.String(200), nullable=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_actors_kind", "actors", ["kind"])
    op.create_index("ix_actors_tenant_id", "actors", ["tenant_id"])

    # --- Portfolios + ACL --------------------------------------------
    op.create_table(
        "portfolios",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id"),
            nullable=False,
        ),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("base_ccy", sa.CHAR(3), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_portfolios_tenant_id", "portfolios", ["tenant_id"])

    role = postgresql.ENUM(
        "viewer", "trader", "manager", name="portfoliorole", create_type=False
    )
    role.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "actor_portfolio_access",
        sa.Column(
            "actor_id",
            sa.String(200),
            sa.ForeignKey("actors.id"),
            primary_key=True,
        ),
        sa.Column(
            "portfolio_id",
            sa.String(128),
            sa.ForeignKey("portfolios.id"),
            primary_key=True,
        ),
        sa.Column("role", role, nullable=False),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # --- Portfolio policy overrides ----------------------------------
    op.create_table(
        "portfolio_policies",
        sa.Column(
            "portfolio_id",
            sa.String(128),
            sa.ForeignKey("portfolios.id"),
            primary_key=True,
        ),
        sa.Column("materiality_usd", sa.Numeric(20, 4), nullable=False),
        sa.Column("require_rationale_usd", sa.Numeric(20, 4), nullable=False),
        sa.Column(
            "llm_blocked_tools",
            postgresql.ARRAY(sa.String(64)),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_by",
            sa.String(200),
            sa.ForeignKey("actors.id"),
            nullable=False,
        ),
    )

    # --- Audit events (append-only) ----------------------------------
    event_type = postgresql.ENUM(
        "TOOL_INVOKE",
        "TOOL_ALLOW",
        "POLICY_VIOLATION",
        "APPROVAL_REQUESTED",
        "APPROVAL_RESOLVED",
        "T3_SECOND_APPROVAL",
        name="auditeventtype",
        create_type=False,
    )
    event_type.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "audit_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "ts",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id"),
            nullable=False,
        ),
        sa.Column(
            "actor_id",
            sa.String(200),
            sa.ForeignKey("actors.id"),
            nullable=False,
        ),
        sa.Column("actor_kind", sa.String(16), nullable=False),
        sa.Column("portfolio_id", sa.String(128), nullable=True),
        sa.Column("tool", sa.String(64), nullable=False),
        sa.Column("tier", sa.String(8), nullable=False),
        sa.Column("event_type", event_type, nullable=False),
        sa.Column("notional_usd", sa.Numeric(20, 4), nullable=True),
        sa.Column("request_payload", postgresql.JSONB, nullable=False),
        sa.Column("result", postgresql.JSONB, nullable=True),
        sa.Column("rule_text", sa.Text, nullable=True),
        sa.Column("rule_source", sa.String(200), nullable=True),
        sa.Column("rationale", sa.Text, nullable=True),
        sa.Column("correlation_id", sa.String(64), nullable=True),
        sa.Column("approval_id", sa.String(64), nullable=True),
    )
    op.create_index("ix_audit_tenant_ts", "audit_events", ["tenant_id", sa.text("ts DESC")])
    op.create_index("ix_audit_actor_ts", "audit_events", ["actor_id", sa.text("ts DESC")])
    op.create_index("ix_audit_portfolio_ts", "audit_events", ["portfolio_id", sa.text("ts DESC")])
    op.create_index("ix_audit_tool_ts", "audit_events", ["tool", sa.text("ts DESC")])
    op.create_index("ix_audit_event_type", "audit_events", ["event_type"])

    op.execute(
        """
        CREATE OR REPLACE FUNCTION audit_no_modify()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_events is append-only — UPDATE and DELETE are forbidden';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_no_update BEFORE UPDATE ON audit_events
        FOR EACH ROW EXECUTE FUNCTION audit_no_modify();
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit_events
        FOR EACH ROW EXECUTE FUNCTION audit_no_modify();
        """
    )

    # --- Seed default tenant + portfolio + demo actor ----------------
    op.execute(
        """
        INSERT INTO tenants (id, name) VALUES ('demo', 'BondFoundry Demo Tenant')
        ON CONFLICT DO NOTHING;
        """
    )
    op.execute(
        """
        INSERT INTO actors (id, kind, display_name, tenant_id)
        VALUES ('human:demo-user', 'human', 'Demo User', 'demo')
        ON CONFLICT DO NOTHING;
        """
    )
    op.execute(
        """
        INSERT INTO portfolios (id, tenant_id, name, base_ccy)
        VALUES ('demo:treasury', 'demo', 'Demo Treasury Book', 'USD')
        ON CONFLICT DO NOTHING;
        """
    )
    op.execute(
        """
        INSERT INTO actor_portfolio_access (actor_id, portfolio_id, role)
        VALUES ('human:demo-user', 'demo:treasury', 'manager')
        ON CONFLICT DO NOTHING;
        """
    )

    # --- Add tenant_id to existing domain tables + backfill ----------
    for table in ("trades", "positions", "reports"):
        op.add_column(
            table,
            sa.Column("tenant_id", sa.String(64), nullable=True),
        )
        op.execute(f"UPDATE {table} SET tenant_id = 'demo' WHERE tenant_id IS NULL;")
        op.alter_column(table, "tenant_id", nullable=False)
        op.create_foreign_key(
            f"fk_{table}_tenant_id",
            table,
            "tenants",
            ["tenant_id"],
            ["id"],
        )
        op.create_index(f"ix_{table}_tenant_id", table, ["tenant_id"])

    # Widen the existing portfolio_id strings so they can FK to portfolios.id.
    for table in ("trades", "positions", "reports"):
        op.alter_column(
            table,
            "portfolio_id",
            existing_type=sa.String(50),
            type_=sa.String(128),
            existing_nullable=False,
        )
        # Backfill any non-demo portfolio_id with the demo treasury so the
        # FK applies cleanly. Greenfield deployments are no-ops.
        op.execute(
            f"""
            UPDATE {table} SET portfolio_id = 'demo:treasury'
            WHERE portfolio_id NOT IN (SELECT id FROM portfolios);
            """
        )
        op.create_foreign_key(
            f"fk_{table}_portfolio_id",
            table,
            "portfolios",
            ["portfolio_id"],
            ["id"],
        )


def downgrade() -> None:
    for table in ("trades", "positions", "reports"):
        op.drop_constraint(f"fk_{table}_portfolio_id", table, type_="foreignkey")
        op.alter_column(
            table,
            "portfolio_id",
            existing_type=sa.String(128),
            type_=sa.String(50),
            existing_nullable=False,
        )
        op.drop_index(f"ix_{table}_tenant_id", table_name=table)
        op.drop_constraint(f"fk_{table}_tenant_id", table, type_="foreignkey")
        op.drop_column(table, "tenant_id")

    op.execute("DROP TRIGGER IF EXISTS audit_no_update ON audit_events;")
    op.execute("DROP TRIGGER IF EXISTS audit_no_delete ON audit_events;")
    op.execute("DROP FUNCTION IF EXISTS audit_no_modify();")
    op.drop_index("ix_audit_event_type", table_name="audit_events")
    op.drop_index("ix_audit_tool_ts", table_name="audit_events")
    op.drop_index("ix_audit_portfolio_ts", table_name="audit_events")
    op.drop_index("ix_audit_actor_ts", table_name="audit_events")
    op.drop_index("ix_audit_tenant_ts", table_name="audit_events")
    op.drop_table("audit_events")
    op.execute("DROP TYPE IF EXISTS auditeventtype;")

    op.drop_table("portfolio_policies")

    op.drop_table("actor_portfolio_access")
    op.execute("DROP TYPE IF EXISTS portfoliorole;")
    op.drop_index("ix_portfolios_tenant_id", table_name="portfolios")
    op.drop_table("portfolios")

    op.drop_index("ix_actors_tenant_id", table_name="actors")
    op.drop_index("ix_actors_kind", table_name="actors")
    op.drop_table("actors")
    op.execute("DROP TYPE IF EXISTS actorkind;")

    op.drop_table("tenants")

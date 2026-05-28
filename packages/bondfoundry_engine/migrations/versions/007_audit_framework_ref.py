"""Add framework_ref JSONB column to audit_events.

Revision ID: 007
Revises: 005
Create Date: 2026-05-27

Every audit row carries a structured FrameworkRef pointing to the
FINOS AIGF v2.0 controls + risks it satisfies, plus cross-references
to NIST AI RMF / EU AI Act / ISO 42001 / NIST 800-53r5 / SR 11-7 /
OWASP. Auditors grep by framework id; coverage reports compute
"% of AIGF risks with at least one passing audit row."
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "007"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "audit_events",
        sa.Column(
            "framework_ref",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.create_index(
        "ix_audit_framework_ref_gin",
        "audit_events",
        ["framework_ref"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_audit_framework_ref_gin", table_name="audit_events")
    op.drop_column("audit_events", "framework_ref")

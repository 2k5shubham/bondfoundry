"""Add TOOL_FAIL to auditeventtype enum.

Revision ID: 005
Revises: 004
Create Date: 2026-05-27

Phase A.4 of the FINOS reference rewrite. Closes the audit-log
asymmetry where a handler exception between ``gate.enforce()`` (writes
TOOL_INVOKE) and ``record_tool_allow()`` (writes TOOL_ALLOW) left a
dangling TOOL_INVOKE with no matching outcome row. Every state-mutating
MCP tool now writes one of TOOL_ALLOW or TOOL_FAIL — never neither.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE auditeventtype ADD VALUE IF NOT EXISTS 'TOOL_FAIL';")


def downgrade() -> None:
    # Postgres has no DROP VALUE for enums; rebuild + cast.
    op.execute(
        """
        ALTER TYPE auditeventtype RENAME TO auditeventtype_old;
        CREATE TYPE auditeventtype AS ENUM (
            'TOOL_INVOKE',
            'TOOL_ALLOW',
            'POLICY_VIOLATION',
            'APPROVAL_REQUESTED',
            'APPROVAL_RESOLVED',
            'T3_SECOND_APPROVAL'
        );
        ALTER TABLE audit_events
            ALTER COLUMN event_type
            TYPE auditeventtype
            USING event_type::text::auditeventtype;
        DROP TYPE auditeventtype_old;
        """
    )

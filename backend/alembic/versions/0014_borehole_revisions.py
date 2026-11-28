"""Borehole revision history

Adds the borehole_revisions table for append-only revision snapshots of
lithology intervals. Each revision captures the full state of all intervals
so that list, compare, and restore operations can be performed without
modifying or deleting prior data.

Revision ID: 0014_borehole_revisions
Revises: 0013_field_submission_idempotency
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0014_borehole_revisions"
down_revision: Union[str, None] = "0013_field_submission_idempotency"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(table_name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return table_name in inspector.get_table_names()


def upgrade() -> None:
    if not _table_exists("borehole_revisions"):
        op.create_table(
            "borehole_revisions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("borehole_id", sa.Integer(), nullable=False),
            sa.Column("revision_number", sa.Integer(), nullable=False),
            sa.Column("created_by", sa.String(160), nullable=False, server_default="system"),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("(datetime('now'))"),
            ),
            sa.Column("change_reason", sa.Text(), nullable=True),
            sa.Column("snapshot", sa.JSON(), nullable=False),
            sa.ForeignKeyConstraint(["borehole_id"], ["boreholes.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_borehole_revisions_borehole_number",
            "borehole_revisions",
            ["borehole_id", "revision_number"],
        )
        op.create_index(
            "ix_borehole_revisions_borehole_id",
            "borehole_revisions",
            ["borehole_id"],
        )


def downgrade() -> None:
    if _table_exists("borehole_revisions"):
        op.drop_index("ix_borehole_revisions_borehole_id", table_name="borehole_revisions")
        op.drop_index("ix_borehole_revisions_borehole_number", table_name="borehole_revisions")
        op.drop_table("borehole_revisions")

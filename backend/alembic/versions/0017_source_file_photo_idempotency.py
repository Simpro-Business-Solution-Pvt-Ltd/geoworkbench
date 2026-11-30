"""Repair the photo-upload schema omitted by the retained 0014 placeholder.

Revision ID: 0017_source_file_photo_idempotency
Revises: 0016_correction_evidence
"""
from alembic import op
import sqlalchemy as sa

revision = "0017_source_file_photo_idempotency"
down_revision = "0016_correction_evidence"
branch_labels = None
depends_on = None

INDEX_NAME = "uq_source_files_borehole_client_photo"


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "client_photo_id" not in {
        column["name"] for column in inspector.get_columns("source_files")
    }:
        op.add_column("source_files", sa.Column("client_photo_id", sa.String(160), nullable=True))
    if INDEX_NAME not in {index["name"] for index in inspector.get_indexes("source_files")}:
        op.create_index(INDEX_NAME, "source_files", ["borehole_id", "client_photo_id"], unique=True)


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if INDEX_NAME in {index["name"] for index in inspector.get_indexes("source_files")}:
        op.drop_index(INDEX_NAME, table_name="source_files")
    if "client_photo_id" in {
        column["name"] for column in inspector.get_columns("source_files")
    }:
        op.drop_column("source_files", "client_photo_id")

"""Photo upload idempotency (retained)

This migration was applied to the retained QA database before the strategy
branch was synced. It is preserved here as a no-op stub to maintain the
alembic revision chain integrity.

Revision ID: 0014_photo_upload_idempotency
Revises: 0013_field_submission_idempotency
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0014_photo_upload_idempotency"
down_revision: Union[str, None] = "0013_field_submission_idempotency"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

"""Add hashed per-account login backoff state.

Revision ID: 9d2c43f10a6b
Revises: f2b7c401a953
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9d2c43f10a6b"
down_revision: Union[str, None] = "f2b7c401a953"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "admin_login_throttles",
        sa.Column("email_hash", sa.String(length=64), primary_key=True),
        sa.Column("failures", sa.Integer(), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_failed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_admin_login_throttles_last_failed_at",
        "admin_login_throttles",
        ["last_failed_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_admin_login_throttles_last_failed_at", table_name="admin_login_throttles")
    op.drop_table("admin_login_throttles")

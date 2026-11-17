"""Track n8n contact reply claims and delivery results.

Revision ID: b91c4d7e2a60
Revises: a5c27d91e682
Create Date: 2026-11-17
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b91c4d7e2a60"
down_revision: Union[str, None] = "a5c27d91e682"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "contact_messages",
        sa.Column("reply_status", sa.String(length=16), server_default="unreplied", nullable=False),
    )
    op.add_column("contact_messages", sa.Column("reply_claim_id", sa.String(length=36), nullable=True))
    op.add_column("contact_messages", sa.Column("reply_claimed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("contact_messages", sa.Column("replied_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("contact_messages", sa.Column("reply_provider_id", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("contact_messages", "reply_provider_id")
    op.drop_column("contact_messages", "replied_at")
    op.drop_column("contact_messages", "reply_claimed_at")
    op.drop_column("contact_messages", "reply_claim_id")
    op.drop_column("contact_messages", "reply_status")

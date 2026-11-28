"""Add optional blog summaries and publication timestamps.

Revision ID: d4a9e1c27b30
Revises: a5c27d91e682
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4a9e1c27b30"
down_revision: Union[str, None] = "a5c27d91e682"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("blog_posts", sa.Column("summary", sa.String(length=320), nullable=True))
    op.add_column("blog_posts", sa.Column("published_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE blog_posts SET published_at = created_at WHERE published = TRUE AND published_at IS NULL")


def downgrade() -> None:
    op.drop_column("blog_posts", "published_at")
    op.drop_column("blog_posts", "summary")

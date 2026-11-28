"""Add optional strong/basic classification to skills.

Revision ID: f2b7c401a953
Revises: e6b14f8a3c20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f2b7c401a953"
down_revision: Union[str, None] = "e6b14f8a3c20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("skills", sa.Column("level", sa.String(length=16), nullable=True))


def downgrade() -> None:
    op.drop_column("skills", "level")

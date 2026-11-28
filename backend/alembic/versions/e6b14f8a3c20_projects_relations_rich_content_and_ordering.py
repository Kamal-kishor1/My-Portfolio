"""Add project relations, rich optional fields, and persisted ordering.

Revision ID: e6b14f8a3c20
Revises: d4a9e1c27b30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "e6b14f8a3c20"
down_revision: Union[str, None] = "d4a9e1c27b30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("projects", sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("projects", sa.Column("slug_locked", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("projects", sa.Column("problem", sa.Text(), nullable=True))
    op.add_column("projects", sa.Column("my_role", sa.Text(), nullable=True))
    op.add_column("projects", sa.Column("architecture_notes", sa.Text(), nullable=True))
    op.add_column("projects", sa.Column("challenges", sa.Text(), nullable=True))
    op.add_column("projects", sa.Column("outcomes", sa.Text(), nullable=True))
    op.add_column("projects", sa.Column("metrics", sa.JSON(), nullable=True))
    op.add_column("projects", sa.Column("tenant_isolation_test", sa.Text(), nullable=True))
    op.add_column("projects", sa.Column("gallery", sa.JSON(), nullable=True))
    op.add_column("projects", sa.Column("demo_url", sa.String(), nullable=True))
    op.add_column("projects", sa.Column("deployment_url", sa.String(), nullable=True))
    op.execute(sa.text("""
        WITH ranked AS (
            SELECT id, ROW_NUMBER() OVER (ORDER BY featured DESC, created_at DESC, id DESC) - 1 AS position
            FROM projects
        )
        UPDATE projects SET sort_order = ranked.position, slug_locked = projects.published
        FROM ranked WHERE projects.id = ranked.id
    """))
    op.alter_column("projects", "sort_order", server_default=None)
    op.alter_column("projects", "slug_locked", server_default=None)

    op.add_column("blog_posts", sa.Column("project_id", sa.Integer(), nullable=True))
    op.add_column("blog_posts", sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("blog_posts", sa.Column("slug_locked", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.create_foreign_key(
        "fk_blog_posts_project_id_projects", "blog_posts", "projects", ["project_id"], ["id"], ondelete="SET NULL"
    )
    op.create_index("ix_blog_posts_project_id", "blog_posts", ["project_id"])
    op.execute(sa.text("""
        WITH ranked AS (
            SELECT id, ROW_NUMBER() OVER (ORDER BY created_at DESC, id DESC) - 1 AS position
            FROM blog_posts
        )
        UPDATE blog_posts SET sort_order = ranked.position, slug_locked = blog_posts.published
        FROM ranked WHERE blog_posts.id = ranked.id
    """))
    op.alter_column("blog_posts", "sort_order", server_default=None)
    op.alter_column("blog_posts", "slug_locked", server_default=None)

    op.create_table(
        "skills",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["category_id"], ["resume_entries.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_skills_category_id", "skills", ["category_id"])
    op.execute(sa.text("""
        INSERT INTO skills (category_id, name, sort_order)
        SELECT resume_entries.id, btrim(parts.name), parts.position - 1
        FROM resume_entries
        CROSS JOIN LATERAL regexp_split_to_table(COALESCE(resume_entries.description, ''), '·')
            WITH ORDINALITY AS parts(name, position)
        WHERE resume_entries.type = 'skill' AND btrim(parts.name) <> ''
    """))
    op.alter_column("skills", "sort_order", server_default=None)


def downgrade() -> None:
    op.drop_index("ix_skills_category_id", table_name="skills")
    op.drop_table("skills")
    op.drop_index("ix_blog_posts_project_id", table_name="blog_posts")
    op.drop_constraint("fk_blog_posts_project_id_projects", "blog_posts", type_="foreignkey")
    op.drop_column("blog_posts", "slug_locked")
    op.drop_column("blog_posts", "sort_order")
    op.drop_column("blog_posts", "project_id")
    for column in (
        "deployment_url", "demo_url", "gallery", "tenant_isolation_test", "metrics", "outcomes",
        "challenges", "architecture_notes", "my_role", "problem", "slug_locked", "sort_order",
    ):
        op.drop_column("projects", column)

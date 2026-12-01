from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, func, JSON
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.services.object_storage import resolve_media_url


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False, index=True)
    summary = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    tech_stack = Column(ARRAY(String), nullable=True)
    repo_url = Column(String, nullable=True)
    live_url = Column(String, nullable=True)
    cover_image_id = Column(Integer, ForeignKey("media.id"), nullable=True)
    published = Column(Boolean, default=False, nullable=False)
    featured = Column(Boolean, default=False, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    slug_locked = Column(Boolean, default=False, nullable=False)
    problem = Column(Text, nullable=True)
    my_role = Column(Text, nullable=True)
    architecture_notes = Column(Text, nullable=True)
    challenges = Column(Text, nullable=True)
    outcomes = Column(Text, nullable=True)
    metrics = Column(JSON, nullable=True)
    tenant_isolation_test = Column(Text, nullable=True)
    gallery = Column(JSON, nullable=True)
    demo_url = Column(String, nullable=True)
    deployment_url = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    cover_image = relationship("Media", foreign_keys=[cover_image_id], lazy="joined")
    blog_posts = relationship(
        "BlogPost", back_populates="project", passive_deletes=True,
        order_by="BlogPost.sort_order",
    )

    @property
    def related_post_count(self) -> int:
        return len(self.blog_posts)

    @property
    def related_posts(self):
        return [post for post in self.blog_posts if post.published]

    @property
    def cover_image_url(self) -> str | None:
        return (
            resolve_media_url(self.cover_image.url, self.cover_image.storage_key)
            if self.cover_image
            else None
        )

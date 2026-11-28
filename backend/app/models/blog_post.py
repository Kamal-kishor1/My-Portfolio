from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.services.object_storage import resolve_media_url


class BlogPost(Base):
    __tablename__ = "blog_posts"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False, index=True)
    content = Column(Text, nullable=False)
    summary = Column(String(320), nullable=True)
    cover_image_id = Column(Integer, ForeignKey("media.id"), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    published = Column(Boolean, default=False, nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)
    sort_order = Column(Integer, default=0, nullable=False)
    slug_locked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    cover_image = relationship("Media", foreign_keys=[cover_image_id], lazy="joined")
    project = relationship("Project", back_populates="blog_posts")

    @property
    def cover_image_url(self) -> str | None:
        return (
            resolve_media_url(self.cover_image.url, self.cover_image.storage_key)
            if self.cover_image
            else None
        )

    @property
    def cover_image_alt_text(self) -> str | None:
        return self.cover_image.alt_text if self.cover_image else None

    @property
    def related_project(self):
        return self.project if self.project and self.project.published else None


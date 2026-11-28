from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class BlogPostBase(BaseModel):
    title: str
    content: str
    summary: Optional[str] = Field(default=None, max_length=320)
    cover_image_id: Optional[int] = None
    published: bool = False
    project_id: Optional[int] = None


class BlogPostCreate(BlogPostBase):
    slug: Optional[str] = Field(default=None, description="Auto-generated from title if omitted.")


class BlogPostUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = Field(default=None, max_length=320)
    cover_image_id: Optional[int] = None
    published: Optional[bool] = None
    project_id: Optional[int] = None


class BlogPostProjectRef(BaseModel):
    title: str
    slug: str

    model_config = {"from_attributes": True}


class BlogPostOut(BlogPostBase):
    id: int
    slug: str
    cover_image_url: Optional[str] = None
    cover_image_alt_text: Optional[str] = None
    published_at: Optional[datetime] = None
    sort_order: int = 0
    slug_locked: bool = False
    related_project: Optional[BlogPostProjectRef] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class BlogPostListItem(BaseModel):
    """Lighter-weight shape for list views - omits full content."""

    id: int
    title: str
    slug: str
    summary: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    reading_time_minutes: int = 1
    cover_image_url: Optional[str] = None
    cover_image_alt_text: Optional[str] = None
    published: bool
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


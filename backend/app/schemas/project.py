from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ProjectMetric(BaseModel):
    label: str = Field(min_length=1)
    value: Optional[str] = None
    baseline: Optional[str] = None
    test_conditions: Optional[str] = None


class ProjectGalleryImage(BaseModel):
    url: str = Field(min_length=1)
    alt_text: str = Field(min_length=1)


class ProjectBase(BaseModel):
    title: str
    summary: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[list[str]] = None
    repo_url: Optional[str] = None
    live_url: Optional[str] = None
    cover_image_id: Optional[int] = None
    published: bool = False
    featured: bool = False
    problem: Optional[str] = None
    my_role: Optional[str] = None
    architecture_notes: Optional[str] = None
    challenges: Optional[str] = None
    outcomes: Optional[str] = None
    metrics: Optional[list[ProjectMetric]] = None
    tenant_isolation_test: Optional[str] = None
    gallery: Optional[list[ProjectGalleryImage]] = None
    demo_url: Optional[str] = None
    deployment_url: Optional[str] = None


class ProjectCreate(ProjectBase):
    slug: Optional[str] = Field(
        default=None,
        description="Auto-generated from title if omitted.",
    )


class ProjectUpdate(BaseModel):
    """All fields optional - PATCH semantics, only provided fields are updated."""

    title: Optional[str] = None
    slug: Optional[str] = None
    summary: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[list[str]] = None
    repo_url: Optional[str] = None
    live_url: Optional[str] = None
    cover_image_id: Optional[int] = None
    published: Optional[bool] = None
    featured: Optional[bool] = None
    problem: Optional[str] = None
    my_role: Optional[str] = None
    architecture_notes: Optional[str] = None
    challenges: Optional[str] = None
    outcomes: Optional[str] = None
    metrics: Optional[list[ProjectMetric]] = None
    tenant_isolation_test: Optional[str] = None
    gallery: Optional[list[ProjectGalleryImage]] = None
    demo_url: Optional[str] = None
    deployment_url: Optional[str] = None


class ProjectOut(ProjectBase):
    id: int
    slug: str
    sort_order: int = 0
    cover_image_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}  # lets .model_validate() read straight from the ORM object


class ProjectRelatedPost(BaseModel):
    title: str
    slug: str

    model_config = {"from_attributes": True}


class ProjectDetailOut(ProjectOut):
    related_posts: list[ProjectRelatedPost] = Field(default_factory=list)


class ProjectAdminOut(ProjectOut):
    slug_locked: bool = False
    related_post_count: int = 0


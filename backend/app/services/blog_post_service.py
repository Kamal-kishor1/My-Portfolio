from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.core.slugify import slugify
from app.models.blog_post import BlogPost
from app.models.project import Project
from app.repositories import blog_post_repository
from app.schemas.blog_post import BlogPostCreate, BlogPostUpdate
from app.services.blog_content import extract_tags, first_paragraph_summary, reading_time_minutes


def _unique_slug(db: Session, base_slug: str, exclude_id: int | None = None) -> str:
    slug = base_slug
    suffix = 2
    while True:
        existing = blog_post_repository.get_by_slug(db, slug)
        if not existing or existing.id == exclude_id:
            return slug
        slug = f"{base_slug}-{suffix}"
        suffix += 1


def list_posts(db: Session, published_only: bool) -> list[BlogPost]:
    return blog_post_repository.get_all(db, published_only=published_only)


def list_post_summaries(db: Session, published_only: bool) -> list[dict]:
    return [
        {
            "id": post.id,
            "title": post.title,
            "slug": post.slug,
            "summary": post.summary or first_paragraph_summary(post.content),
            "tags": extract_tags(post.content),
            "reading_time_minutes": reading_time_minutes(post.content),
            "cover_image_url": post.cover_image_url,
            "cover_image_alt_text": post.cover_image_alt_text,
            "published": post.published,
            "published_at": post.published_at,
            "created_at": post.created_at,
            "updated_at": post.updated_at,
        }
        for post in list_posts(db, published_only)
    ]


def get_post_or_404(db: Session, post_id: int) -> BlogPost:
    post = blog_post_repository.get_by_id(db, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Blog post not found")
    return post


def get_published_post_by_slug_or_404(db: Session, slug: str) -> BlogPost:
    post = blog_post_repository.get_by_slug(db, slug)
    if not post or not post.published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Blog post not found")
    return post


def create_post(db: Session, payload: BlogPostCreate) -> BlogPost:
    base_slug = slugify(payload.slug or payload.title)
    slug = _unique_slug(db, base_slug)
    values = payload.model_dump(exclude={"slug"})
    if values.get("project_id") is not None and not db.query(Project.id).filter(Project.id == values["project_id"]).first():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Project not found")
    if values.get("published"):
        values["published_at"] = datetime.now(timezone.utc)
    values["slug_locked"] = bool(values.get("published"))
    values["sort_order"] = (db.query(BlogPost.sort_order).order_by(BlogPost.sort_order).first() or (0,))[0] - 1
    post = BlogPost(**{**values, "slug": slug})
    return blog_post_repository.create(db, post)


def update_post(db: Session, post_id: int, payload: BlogPostUpdate) -> BlogPost:
    post = get_post_or_404(db, post_id)
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("project_id") is not None and not db.query(Project.id).filter(Project.id == updates["project_id"]).first():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Project not found")
    if updates.get("published") is True and not post.published and post.published_at is None:
        updates["published_at"] = datetime.now(timezone.utc)
    if updates.get("published") is True:
        updates["slug_locked"] = True
    if "slug" in updates and updates["slug"]:
        requested_slug = slugify(updates["slug"])
        if post.slug_locked and requested_slug != post.slug:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A published post slug cannot be changed")
        updates["slug"] = _unique_slug(db, requested_slug, exclude_id=post_id)
    return blog_post_repository.update(db, post, updates)


def delete_post(db: Session, post_id: int) -> None:
    post = get_post_or_404(db, post_id)
    blog_post_repository.delete(db, post)


def reorder_posts(db: Session, ids: list[int]) -> None:
    blog_post_repository.reorder(db, ids)

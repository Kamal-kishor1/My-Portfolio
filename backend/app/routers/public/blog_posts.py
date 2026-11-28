from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.blog_post import BlogPostOut, BlogPostListItem
from app.services import blog_post_service

router = APIRouter(prefix="/api/blog-posts", tags=["public:blog"])


@router.get("/", response_model=list[BlogPostListItem])
def list_published_posts(response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return blog_post_service.list_post_summaries(db, published_only=True)


@router.get("/{slug}", response_model=BlogPostOut)
def get_published_post(slug: str, response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    post = blog_post_service.get_published_post_by_slug_or_404(db, slug)
    result = BlogPostOut.model_validate(post)
    if result.related_project is None:
        result.project_id = None
    return result

from sqlalchemy.orm import Session

from app.models.blog_post import BlogPost


def get_all(db: Session, published_only: bool = False) -> list[BlogPost]:
    query = db.query(BlogPost)
    if published_only:
        query = query.filter(BlogPost.published.is_(True))
    return query.order_by(BlogPost.sort_order, BlogPost.id).all()


def get_by_id(db: Session, post_id: int) -> BlogPost | None:
    return db.query(BlogPost).filter(BlogPost.id == post_id).first()


def get_by_slug(db: Session, slug: str) -> BlogPost | None:
    return db.query(BlogPost).filter(BlogPost.slug == slug).first()


def create(db: Session, post: BlogPost) -> BlogPost:
    db.add(post)
    db.flush()
    return post


def update(db: Session, post: BlogPost, updates: dict) -> BlogPost:
    for field, value in updates.items():
        setattr(post, field, value)
    db.flush()
    return post


def delete(db: Session, post: BlogPost) -> None:
    db.delete(post)
    db.flush()


def reorder(db: Session, ids: list[int]) -> None:
    posts = db.query(BlogPost).with_for_update(of=BlogPost).all()
    if len(posts) != len(ids) or {post.id for post in posts} != set(ids):
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Blog order is stale; reload and try again")
    positions = {post_id: index for index, post_id in enumerate(ids)}
    for post in posts:
        post.sort_order = positions[post.id]
    db.flush()

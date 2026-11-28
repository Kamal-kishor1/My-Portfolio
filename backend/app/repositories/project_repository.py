from sqlalchemy.orm import Session

from app.models.project import Project


def get_all(db: Session, published_only: bool = False) -> list[Project]:
    query = db.query(Project)
    if published_only:
        query = query.filter(Project.published.is_(True))
    return query.order_by(Project.sort_order, Project.id).all()


def get_by_id(db: Session, project_id: int) -> Project | None:
    return db.query(Project).filter(Project.id == project_id).first()


def get_by_slug(db: Session, slug: str) -> Project | None:
    return db.query(Project).filter(Project.slug == slug).first()


def count_posts(db: Session, project_id: int) -> int:
    from app.models.blog_post import BlogPost

    return db.query(BlogPost.id).filter(BlogPost.project_id == project_id).count()


def reorder(db: Session, ids: list[int]) -> None:
    projects = db.query(Project).with_for_update(of=Project).all()
    if len(projects) != len(ids) or {project.id for project in projects} != set(ids):
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Project order is stale; reload and try again")
    positions = {project_id: index for index, project_id in enumerate(ids)}
    for project in projects:
        project.sort_order = positions[project.id]
    db.flush()


def create(db: Session, project: Project) -> Project:
    db.add(project)
    db.flush()
    return project


def update(db: Session, project: Project, updates: dict) -> Project:
    for field, value in updates.items():
        setattr(project, field, value)
    db.flush()
    return project


def delete(db: Session, project: Project) -> None:
    db.delete(project)
    db.flush()

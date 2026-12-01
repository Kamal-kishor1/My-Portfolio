from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_role
from app.models.admin_audit_log import AdminAuditLog
from app.models.blog_post import BlogPost
from app.models.contact_message import ContactMessage
from app.models.media import Media
from app.models.project import Project
from app.models.resume_entry import ResumeEntry
from app.models.seo_meta import SeoMeta
from app.models.user import User
from app.schemas.admin_audit_log import AdminAuditLogOut
from app.schemas.project import ProjectOut

router = APIRouter(prefix="/admin/overview", tags=["admin:overview"])
_require_editor = require_role("admin", "editor")


@router.get("/")
def get_overview(db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    counts = db.execute(select(
        select(func.count(Project.id)).scalar_subquery().label("projects"),
        select(func.count(Project.id)).where(Project.published.is_(True)).scalar_subquery().label("published_projects"),
        select(func.count(BlogPost.id)).scalar_subquery().label("posts"),
        select(func.count(BlogPost.id)).where(BlogPost.published.is_(True)).scalar_subquery().label("published_posts"),
        select(func.count(ContactMessage.id)).scalar_subquery().label("messages"),
        select(func.count(ContactMessage.id)).where(ContactMessage.is_read.is_(False)).scalar_subquery().label("unread_messages"),
        select(func.count(Media.id)).scalar_subquery().label("media"),
        select(func.count(ResumeEntry.id)).scalar_subquery().label("resume_entries"),
        select(func.count(SeoMeta.id)).scalar_subquery().label("seo_entries"),
    )).mappings().one()
    projects = db.query(Project).order_by(Project.updated_at.desc(), Project.id.desc()).limit(5).all()
    activity = []
    if current_user.role == "admin":
        rows = (
            db.query(AdminAuditLog, User.email)
            .outerjoin(User, User.id == AdminAuditLog.actor_user_id)
            .order_by(AdminAuditLog.created_at.desc(), AdminAuditLog.id.desc())
            .limit(8)
            .all()
        )
        activity = [
            {"id": entry.id, "actor_user_id": entry.actor_user_id, "actor_email": email,
             "action": entry.action, "entity_type": entry.entity_type, "entity_id": entry.entity_id,
             "created_at": entry.created_at}
            for entry, email in rows
        ]
    return {
        "counts": dict(counts),
        "recent_projects": [ProjectOut.model_validate(project).model_dump(mode="json") for project in projects],
        "activity": [AdminAuditLogOut.model_validate(entry).model_dump(mode="json") for entry in activity],
    }

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_role
from app.models.user import User
from app.schemas.skill import SkillCategoryOut, SkillCreate, SkillOut, SkillReorder, SkillUpdate
from app.services import skill_service
from app.services.admin_audit import record_admin_action

router = APIRouter(prefix="/admin/skills", tags=["admin:skills"])
_require_editor = require_role("admin", "editor")


@router.get("/", response_model=list[SkillCategoryOut])
def list_skill_categories(db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    return skill_service.list_categories(db, include_empty=True, include_excluded=True)


@router.post("/", response_model=SkillOut, status_code=status.HTTP_201_CREATED)
def create_skill(payload: SkillCreate, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    skill = skill_service.create_skill(db, payload.category_id, payload.name)
    record_admin_action(db, current_user, "create", "skill", skill.id)
    db.commit()
    db.refresh(skill)
    return skill


@router.patch("/{skill_id}", response_model=SkillOut)
def update_skill(skill_id: int, payload: SkillUpdate, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    skill = skill_service.update_skill_level(db, skill_id, payload.level)
    record_admin_action(db, current_user, "update", "skill", skill.id)
    db.commit()
    db.refresh(skill)
    return skill


@router.delete("/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(skill_id: int, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    skill_service.delete_skill(db, skill_id)
    record_admin_action(db, current_user, "delete", "skill", skill_id)
    db.commit()


@router.post("/reorder", status_code=status.HTTP_204_NO_CONTENT)
def reorder_skills(payload: SkillReorder, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    skill_service.reorder_skills(db, payload.category_ids, [item.model_dump() for item in payload.categories])
    record_admin_action(db, current_user, "reorder", "skill", "all")
    db.commit()

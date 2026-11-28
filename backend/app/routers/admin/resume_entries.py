from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.models.resume_entry import ResumeEntry
from app.dependencies.auth import require_role
from app.schemas.resume_entry import ResumeEntryBase, ResumeEntryUpdate, ResumeEntryOut
from app.schemas.ordering import ReorderItems
from app.models.skill import Skill
from app.services import skill_service
from app.services.admin_audit import record_admin_action

router = APIRouter(prefix="/admin/resume-entries", tags=["admin:resume"])
_require_editor = require_role("admin", "editor")


@router.get("/", response_model=list[ResumeEntryOut])
def list_entries(db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    return db.query(ResumeEntry).order_by(ResumeEntry.sort_order, ResumeEntry.id).all()


@router.post("/reorder", status_code=status.HTTP_204_NO_CONTENT)
def reorder_entries(payload: ReorderItems, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    if payload.item_type not in {"experience", "education", "skill"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A valid resume entry type is required")
    entries = db.query(ResumeEntry).filter(ResumeEntry.type == payload.item_type).with_for_update().all()
    if len(entries) != len(payload.ids) or {entry.id for entry in entries} != set(payload.ids):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Resume entry order is stale; reload and try again")
    positions = {entry_id: index + 1 for index, entry_id in enumerate(payload.ids)}
    for entry in entries:
        entry.sort_order = positions[entry.id]
    record_admin_action(db, current_user, "reorder", f"resume_{payload.item_type}", "all")
    db.commit()


@router.post("/", response_model=ResumeEntryOut, status_code=status.HTTP_201_CREATED)
def create_entry(payload: ResumeEntryBase, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    values = payload.model_dump()
    values["sort_order"] = (db.query(ResumeEntry.sort_order).filter(ResumeEntry.type == payload.type).order_by(ResumeEntry.sort_order.desc()).first() or (-1,))[0] + 1
    entry = ResumeEntry(**values)
    db.add(entry)
    db.flush()
    if entry.type == "skill":
        skill_service.sync_category_from_text(db, entry)
    record_admin_action(db, current_user, "create", "resume_entry", entry.id)
    db.commit()
    db.refresh(entry)
    return entry


@router.patch("/{entry_id}", response_model=ResumeEntryOut)
def update_entry(
    entry_id: int, payload: ResumeEntryUpdate, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)
):
    entry = db.query(ResumeEntry).filter(ResumeEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume entry not found")
    old_type = entry.type
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    if old_type == "skill" and entry.type != "skill":
        db.query(Skill).filter(Skill.category_id == entry_id).delete(synchronize_session=False)
    elif entry.type == "skill" and ("description" in payload.model_fields_set or old_type != "skill"):
        skill_service.sync_category_from_text(db, entry)
    record_admin_action(db, current_user, "update", "resume_entry", entry.id)
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(entry_id: int, db: Session = Depends(get_db), current_user: User = Depends(_require_editor)):
    entry = db.query(ResumeEntry).filter(ResumeEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume entry not found")
    db.delete(entry)
    record_admin_action(db, current_user, "delete", "resume_entry", entry_id)
    db.commit()

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.resume_entry import ResumeEntry
from app.models.skill import Skill

SKILL_EXCLUSIONS = {"Certifications & Training", "Leadership & Activities"}


def split_skill_text(description: str | None) -> list[str]:
    return [part.strip() for part in (description or "").split("·") if part.strip()]


def sync_category_from_text(db: Session, category: ResumeEntry) -> None:
    names = split_skill_text(category.description)
    available = db.query(Skill).filter(Skill.category_id == category.id).order_by(Skill.sort_order, Skill.id).all()
    for index, name in enumerate(names):
        match_index = next((i for i, item in enumerate(available) if item.name == name), None)
        skill = available.pop(match_index) if match_index is not None else Skill(category_id=category.id, name=name)
        skill.name = name
        skill.category_id = category.id
        skill.sort_order = index
        db.add(skill)
    for skill in available:
        db.delete(skill)
    db.flush()


def list_categories(db: Session, include_empty: bool, include_excluded: bool = False) -> list[dict]:
    categories = db.query(ResumeEntry).filter(ResumeEntry.type == "skill").order_by(ResumeEntry.sort_order, ResumeEntry.id).all()
    skills = db.query(Skill).order_by(Skill.category_id, Skill.sort_order, Skill.id).all()
    grouped: dict[int, list[Skill]] = {}
    for skill in skills:
        grouped.setdefault(skill.category_id, []).append(skill)
    result = []
    for category in categories:
        items = grouped.get(category.id, [])
        if not include_empty and not items:
            continue
        if not include_excluded and category.title in SKILL_EXCLUSIONS:
            continue
        result.append({"id": category.id, "title": category.title, "sort_order": category.sort_order, "skills": items})
    return result


def create_skill(db: Session, category_id: int, name: str) -> Skill:
    category = db.query(ResumeEntry).filter(ResumeEntry.id == category_id, ResumeEntry.type == "skill").first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill category not found")
    cleaned = name.strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Skill name cannot be empty")
    if db.query(Skill.id).filter(Skill.category_id == category_id, Skill.name == cleaned).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill already exists in this category")
    order = db.query(Skill.sort_order).filter(Skill.category_id == category_id).order_by(Skill.sort_order.desc()).first()
    skill = Skill(category_id=category_id, name=cleaned, sort_order=(order[0] + 1) if order else 0)
    db.add(skill)
    db.flush()
    category.description = " · ".join(split_skill_text(category.description) + [cleaned])
    db.flush()
    return skill


def update_skill_level(db: Session, skill_id: int, level: str | None) -> Skill:
    skill = db.query(Skill).filter(Skill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    skill.level = level
    db.flush()
    return skill


def delete_skill(db: Session, skill_id: int) -> int:
    skill = db.query(Skill).filter(Skill.id == skill_id).with_for_update().first()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    category = db.query(ResumeEntry).filter(ResumeEntry.id == skill.category_id).with_for_update().first()
    category_id = skill.category_id
    db.delete(skill)
    db.flush()
    remaining = db.query(Skill).filter(Skill.category_id == category_id).order_by(Skill.sort_order, Skill.id).all()
    for index, item in enumerate(remaining):
        item.sort_order = index
    category.description = " · ".join(item.name for item in remaining) or None
    db.flush()
    return category_id


def reorder_skills(db: Session, category_ids: list[int], category_orders: list[dict]) -> None:
    categories = db.query(ResumeEntry).filter(ResumeEntry.type == "skill").with_for_update().all()
    requested_category_ids = list(category_ids)
    existing_category_ids = {category.id for category in categories}
    supplied_ids = [item["category_id"] for item in category_orders]
    if len(requested_category_ids) != len(existing_category_ids) or set(requested_category_ids) != existing_category_ids or len(supplied_ids) != len(existing_category_ids) or set(supplied_ids) != existing_category_ids:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill categories changed; reload and try again")
    skills = db.query(Skill).with_for_update().all()
    skill_by_id = {skill.id: skill for skill in skills}
    requested_skill_ids = [skill_id for item in category_orders for skill_id in item["skill_ids"]]
    if len(requested_skill_ids) != len(set(requested_skill_ids)) or set(requested_skill_ids) != set(skill_by_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skills changed; reload and try again")
    category_by_id = {category.id: category for category in categories}
    ordered_category_ids = requested_category_ids
    for index, category_id in enumerate(ordered_category_ids, start=1):
        category_by_id[category_id].sort_order = index
    for item in category_orders:
        category_id = item["category_id"]
        names = []
        for index, skill_id in enumerate(item["skill_ids"]):
            skill = skill_by_id[skill_id]
            skill.category_id = category_id
            skill.sort_order = index
            names.append(skill.name)
        category_by_id[category_id].description = " · ".join(names) or None
    db.flush()


def resequence_category(db: Session, category_id: int) -> None:
    category = db.query(ResumeEntry).filter(ResumeEntry.id == category_id).first()
    if category and category.type == "skill":
        sync_category_from_text(db, category)

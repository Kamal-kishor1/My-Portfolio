from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.skill import SkillCategoryOut
from app.services.skill_service import list_categories

router = APIRouter(prefix="/api/skills", tags=["public:skills"])


@router.get("/", response_model=list[SkillCategoryOut])
def get_skills(db: Session = Depends(get_db)):
    return list_categories(db, include_empty=False)

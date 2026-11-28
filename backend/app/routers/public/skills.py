from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.skill import SkillCategoryOut
from app.services.skill_service import list_categories

router = APIRouter(prefix="/api/skills", tags=["public:skills"])


@router.get("/", response_model=list[SkillCategoryOut])
def get_skills(response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return list_categories(db, include_empty=False)

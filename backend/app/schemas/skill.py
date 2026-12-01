from typing import Literal

from pydantic import BaseModel


class SkillOut(BaseModel):
    id: int
    category_id: int
    name: str
    sort_order: int
    level: Literal["strong", "basic"] | None = None

    model_config = {"from_attributes": True}


class SkillCategoryOut(BaseModel):
    id: int
    title: str
    sort_order: int
    skills: list[SkillOut]

    model_config = {"from_attributes": True}


class SkillCreate(BaseModel):
    category_id: int
    name: str


class SkillUpdate(BaseModel):
    level: Literal["strong", "basic"] | None = None


class SkillOrderCategory(BaseModel):
    category_id: int
    skill_ids: list[int]


class SkillReorder(BaseModel):
    category_ids: list[int]
    categories: list[SkillOrderCategory]

from pydantic import BaseModel


class SkillOut(BaseModel):
    id: int
    category_id: int
    name: str
    sort_order: int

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


class SkillOrderCategory(BaseModel):
    category_id: int
    skill_ids: list[int]


class SkillReorder(BaseModel):
    category_ids: list[int]
    categories: list[SkillOrderCategory]

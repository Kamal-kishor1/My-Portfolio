from pydantic import BaseModel


class ReorderItems(BaseModel):
    ids: list[int]
    item_type: str | None = None

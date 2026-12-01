from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class MediaCreate(BaseModel):
    filename: str
    url: str
    alt_text: str = Field(min_length=1, max_length=500)

    @field_validator("alt_text")
    @classmethod
    def validate_alt_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Alt text is required for new media.")
        return value


class MediaOut(BaseModel):
    id: int
    filename: str
    url: str
    alt_text: Optional[str] = None
    uploaded_by: Optional[int] = None
    created_at: datetime
    content_type: Optional[str] = None

    model_config = {"from_attributes": True}

from sqlalchemy import Column, ForeignKey, Integer, String

from app.core.database import Base


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True)
    category_id = Column(Integer, ForeignKey("resume_entries.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    level = Column(String(16), nullable=True)

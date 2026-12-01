from typing import Literal

from pydantic import BaseModel, EmailStr, Field, HttpUrl


HeroTextColor = Literal["text", "muted", "accent"]

DEFAULT_HERO_EYEBROW = "Software Engineer · Backend · AI/ML"
DEFAULT_HERO_TITLE_LINE_1 = "I build useful software."
DEFAULT_HERO_TITLE_LINE_2 = "From dependable APIs"
DEFAULT_HERO_TITLE_LINE_3 = "to intelligent applications."
DEFAULT_HERO_SUMMARY = (
    "I'm Kamal Kishor, a software engineer with experience developing backend services "
    "and React interfaces for a multi-tenant learning platform. I enjoy solving practical "
    "problems across software, computer vision, machine learning, and connected devices—"
    "from a well-designed API to a resilient LoRa mesh network."
)
DEFAULT_HERO_PROOF_POINT = "Telite Systems internship · FastAPI · PostgreSQL · React · AWS EC2"


class PublicSiteSettings(BaseModel):
    contact_email: EmailStr | None = None
    linkedin_url: HttpUrl | None = None
    github_url: HttpUrl | None = None
    open_to_work_enabled: bool = True
    open_to_work_text: str = "Open to work · Backend / AI-ML Engineer · India"
    hero_eyebrow: str = DEFAULT_HERO_EYEBROW
    hero_title_line_1: str = DEFAULT_HERO_TITLE_LINE_1
    hero_title_line_2: str = DEFAULT_HERO_TITLE_LINE_2
    hero_title_line_3: str = DEFAULT_HERO_TITLE_LINE_3
    hero_title_line_1_color: HeroTextColor = "text"
    hero_title_line_2_color: HeroTextColor = "muted"
    hero_title_line_3_color: HeroTextColor = "accent"
    hero_summary: str = DEFAULT_HERO_SUMMARY
    hero_proof_point: str = DEFAULT_HERO_PROOF_POINT
    resume_available: bool = False


class AdminSiteSettings(PublicSiteSettings):
    resume_pdf_media_id: int | None = None


class AdminSiteSettingsUpdate(BaseModel):
    contact_email: EmailStr | None = None
    linkedin_url: HttpUrl | None = None
    github_url: HttpUrl | None = None
    open_to_work_enabled: bool
    open_to_work_text: str = Field(min_length=1, max_length=200)
    hero_eyebrow: str | None = Field(default=None, max_length=200)
    hero_title_line_1: str | None = Field(default=None, max_length=200)
    hero_title_line_2: str | None = Field(default=None, max_length=200)
    hero_title_line_3: str | None = Field(default=None, max_length=200)
    hero_title_line_1_color: HeroTextColor | None = None
    hero_title_line_2_color: HeroTextColor | None = None
    hero_title_line_3_color: HeroTextColor | None = None
    hero_summary: str | None = Field(default=None, max_length=1200)
    hero_proof_point: str | None = Field(default=None, max_length=300)
    resume_pdf_media_id: int | None = None


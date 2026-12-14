"""Validated domain models shared by the application layers."""

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class DocumentType(StrEnum):
    RESUME = "resume"
    JOB_DESCRIPTION = "job_description"


class ExtractionResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str = Field(min_length=1)
    page_count: int = Field(ge=1)
    character_count: int = Field(ge=1)
    warnings: tuple[str, ...] = ()


class Skill(BaseModel):
    name: str = Field(min_length=1)
    category: str = Field(default="other", min_length=1)
    evidence: str | None = None


class ResumeProfile(BaseModel):
    skills: tuple[Skill, ...] = ()
    summary: str | None = None
    experience_years: float | None = Field(default=None, ge=0)


class JobProfile(BaseModel):
    required_skills: tuple[Skill, ...] = ()
    preferred_skills: tuple[Skill, ...] = ()
    seniority: str | None = None


class AnalysisRecord(BaseModel):
    id: int | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    model_name: str
    overall_score: float | None = Field(default=None, ge=0, le=1)
    status: str = "created"


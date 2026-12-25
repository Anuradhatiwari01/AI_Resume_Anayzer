from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.errors import ErrorCode


class Check(BaseModel):
    id: str
    passed: bool
    message: str


class ResumeFacts(BaseModel):
    """What was read from the resume. A missing value is left empty, never guessed."""

    skills: list[str]
    experience_years: float | None
    degrees: list[str]


class Report(BaseModel):
    id: UUID
    created_at: datetime
    file_name: str
    score_type: Literal["resume_quality"]
    scoring_version: str
    overall_score: int = Field(ge=0, le=100)
    checks: list[Check]
    resume: ResumeFacts


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorDetail

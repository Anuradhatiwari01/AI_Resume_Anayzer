from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.errors import ErrorCode


class Check(BaseModel):
    id: str
    passed: bool
    message: str


class Report(BaseModel):
    id: UUID
    created_at: datetime
    file_name: str
    score_type: Literal["resume_quality"]
    scoring_version: str
    overall_score: int = Field(ge=0, le=100)
    checks: list[Check]


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorDetail

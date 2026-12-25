from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.errors import ErrorCode


class Check(BaseModel):
    id: str
    passed: bool
    message: str


class Component(BaseModel):
    """One named part of the score. The weight is its share of the total, in percent."""

    key: str
    label: str
    score: int = Field(ge=0, le=100)
    weight: int
    explanation: str
    evidence: list[str]


class MatchedSkill(BaseModel):
    name: str
    importance: Literal["required", "preferred"]
    match_type: Literal["exact", "alias", "implied"]
    evidence: str


class MissingSkill(BaseModel):
    name: str
    importance: Literal["required", "preferred"]


class Skills(BaseModel):
    matched: list[MatchedSkill]
    missing: list[MissingSkill]


class Recommendation(BaseModel):
    id: str
    priority: Literal["high", "medium", "low"]
    message: str
    reason: str
    source: Literal["rule", "ai"]


class AiJobSkill(BaseModel):
    name: str
    importance: Literal["required", "preferred"]
    in_resume: bool


class AiShownSkill(BaseModel):
    """A missing skill that a resume line may show in other words."""

    name: str
    evidence: str


class Ai(BaseModel):
    """What the language model added. None of it changes the score."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    # "unavailable": the call failed or the budget was used up. "off": no call was made.
    status: Literal["ok", "unavailable", "off"] = "off"
    summary: str | None = None
    resume_skills: list[str] = []
    job_skills: list[AiJobSkill] = []
    shown_skills: list[AiShownSkill] = []


class ResumeFacts(BaseModel):
    """What was read from the resume. A missing value is left empty, never guessed."""

    skills: list[str]
    experience_years: float | None
    degrees: list[str]


class Report(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    id: UUID
    created_at: datetime
    file_name: str
    job_title: str | None
    score_type: Literal["resume_quality", "job_match"]
    scoring_version: str
    overall_score: int = Field(ge=0, le=100)
    components: list[Component]
    skills: Skills
    checks: list[Check]
    recommendations: list[Recommendation]
    warnings: list[str]
    resume: ResumeFacts
    # "unavailable": the model failed, so this report is made again on the next upload.
    # Reports saved before meaning was matched have no value.
    semantic_status: Literal["ok", "unavailable", "not_used"] = "not_used"
    ai: Ai = Ai()


class ReportSummary(BaseModel):
    id: UUID
    created_at: datetime
    file_name: str
    job_title: str | None
    score_type: Literal["resume_quality", "job_match"]
    overall_score: int


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorDetail

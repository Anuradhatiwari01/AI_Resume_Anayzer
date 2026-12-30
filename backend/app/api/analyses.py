import hashlib
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Query, Request, Response, UploadFile
from pydantic import AwareDatetime
from sqlalchemy.orm import Session

from app.api.limits import excuse_upload, take_upload
from app.api.owner import get_owner_hash
from app.db import get_session, repository
from app.errors import AppError
from app.parsing import MAX_BYTES, check_file
from app.pipeline import analyze
from app.schemas import ErrorResponse, Report, ReportSummary
from app.scoring.score import SCORING_VERSION

router = APIRouter()

MIN_JOB_CHARS = 100
MAX_JOB_CHARS = 10_000
MAX_TITLE_CHARS = 120

Owner = Annotated[str, Depends(get_owner_hash)]
Database = Annotated[Session, Depends(get_session)]


def _errors(*statuses: int) -> dict:
    return {status: {"model": ErrorResponse} for status in (401, *statuses, 500)}


def _input_hash(content: bytes, description: str | None, title: str | None) -> str:
    """Identifies an analysis. A new scoring version gives a new report."""
    digest = hashlib.sha256()
    for part in (content, (description or "").encode(), (title or "").encode()):
        digest.update(len(part).to_bytes(8, "big") + part)
    digest.update(SCORING_VERSION.encode())
    return digest.hexdigest()


def _not_found() -> AppError:
    return AppError("NOT_FOUND", "This report does not exist or has expired.")


# Plain functions: parsing and queries block, so FastAPI runs them in threads.
@router.post(
    "/analyses",
    status_code=201,
    responses={
        200: {"model": Report, "description": "Saved report"},
        **_errors(413, 415, 422, 429),
    },
)
def create_analysis(
    request: Request,
    response: Response,
    owner: Owner,
    session: Database,
    file: UploadFile,
    job_description: Annotated[str | None, Form()] = None,
    job_title: Annotated[str | None, Form()] = None,
) -> Report:
    description = (job_description or "").strip() or None
    title = (job_title or "").strip() or None
    if description and not MIN_JOB_CHARS <= len(description) <= MAX_JOB_CHARS:
        raise AppError(
            "VALIDATION_ERROR",
            f"The job description must be {MIN_JOB_CHARS} to {MAX_JOB_CHARS:,} characters.",
        )
    if title and len(title) > MAX_TITLE_CHARS:
        raise AppError("VALIDATION_ERROR", f"The job title is over {MAX_TITLE_CHARS} characters.")

    request.app.state.cleanup.run_if_due()
    # One byte over the limit is enough to know the file is too large.
    content = file.file.read(MAX_BYTES + 1)
    input_hash = _input_hash(content, description, title)
    saved = repository.find_by_input(session, owner, input_hash)
    advisor = request.app.state.advisor
    # A report that lacks the model's or the embedding's part is made again.
    incomplete = saved and (
        saved.semantic_status == "unavailable" or (advisor and saved.ai.status != "ok")
    )
    if saved and not incomplete:
        response.status_code = 200
        return saved

    # A wrong type or size is refused before it can cost an upload.
    check_file(content, file.filename or "")
    # Counted here, so that a saved report costs nothing to open again.
    take_upload(request, session)
    try:
        report = analyze(content, file.filename or "", description, title, advisor)
    except AppError:
        excuse_upload(request, session)
        raise
    report.id = repository.save(session, report, owner, input_hash)
    return report


@router.get("/analyses", responses=_errors(422))
def list_analyses(
    owner: Owner,
    session: Database,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    before: AwareDatetime | None = None,
    before_id: uuid.UUID | None = None,
) -> list[ReportSummary]:
    """For the next page, send the last item's created_at and id as before and before_id."""
    if (before is None) != (before_id is None):
        raise AppError("VALIDATION_ERROR", "Send before and before_id together.")
    cursor = (before, before_id) if before else None
    return [
        ReportSummary.model_validate(row, from_attributes=True)
        for row in repository.list_recent(session, owner, limit, cursor)
    ]


@router.get("/analyses/{analysis_id}", responses=_errors(404, 422))
def get_analysis(analysis_id: uuid.UUID, owner: Owner, session: Database) -> Report:
    if report := repository.get(session, owner, analysis_id):
        return report
    raise _not_found()


@router.delete("/analyses/{analysis_id}", status_code=204, responses=_errors(404, 422))
def delete_analysis(analysis_id: uuid.UUID, owner: Owner, session: Database) -> None:
    if not repository.remove(session, owner, analysis_id):
        raise _not_found()

from typing import Annotated

from fastapi import APIRouter, Form, UploadFile

from app.errors import AppError
from app.parsing import MAX_BYTES
from app.pipeline import analyze
from app.schemas import ErrorResponse, Report

router = APIRouter()

MIN_JOB_CHARS = 100
MAX_JOB_CHARS = 10_000
MAX_TITLE_CHARS = 120


# A plain function: parsing is CPU work, so FastAPI runs it in a thread.
@router.post(
    "/analyses",
    status_code=201,
    responses={status: {"model": ErrorResponse} for status in (413, 415, 422, 500)},
)
def create_analysis(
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

    # One byte over the limit is enough to know the file is too large.
    content = file.file.read(MAX_BYTES + 1)
    return analyze(content, file.filename or "", description, title)

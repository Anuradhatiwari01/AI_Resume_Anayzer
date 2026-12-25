from fastapi import APIRouter, UploadFile

from app.parsing import MAX_BYTES
from app.pipeline import analyze
from app.schemas import ErrorResponse, Report

router = APIRouter()


# A plain function: parsing is CPU work, so FastAPI runs it in a thread.
@router.post(
    "/analyses",
    status_code=201,
    responses={status: {"model": ErrorResponse} for status in (413, 415, 422, 500)},
)
def create_analysis(file: UploadFile) -> Report:
    # One byte over the limit is enough to know the file is too large.
    return analyze(file.file.read(MAX_BYTES + 1), file.filename or "")

import logging
import time
import traceback
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.errors import AppError, ErrorCode
from app.logs import request_id
from app.schemas import ErrorDetail, ErrorResponse

logger = logging.getLogger("app.requests")

STATUS: dict[ErrorCode, int] = {
    "INVALID_FILE_TYPE": 415,
    "FILE_TOO_LARGE": 413,
    "UNREADABLE_FILE": 422,
    "NO_TEXT_FOUND": 422,
    "VALIDATION_ERROR": 422,
    "MISSING_OWNER_TOKEN": 401,
    "NOT_FOUND": 404,
    "RATE_LIMITED": 429,
    "INTERNAL": 500,
}


def error_response(
    request: Request, code: ErrorCode, message: str, status: int | None = None
) -> JSONResponse:
    detail = ErrorDetail(code=code, message=message, request_id=request.state.request_id)
    return JSONResponse(ErrorResponse(error=detail).model_dump(), status or STATUS[code])


def add_error_handling(app: FastAPI) -> None:
    """Give every request an id and every failure the same JSON shape.

    Call before adding CORS, so that error responses also get CORS headers.
    """

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, error: AppError):
        response = error_response(request, error.code, error.message)
        if error.retry_after:
            response.headers["Retry-After"] = str(error.retry_after)
        return response

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, error: RequestValidationError):
        fields = ", ".join(str(item["loc"][-1]) for item in error.errors())
        return error_response(request, "VALIDATION_ERROR", f"Invalid or missing: {fields}.")

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, error: HTTPException):
        code: ErrorCode = "NOT_FOUND" if error.status_code == 404 else "VALIDATION_ERROR"
        return error_response(request, code, str(error.detail), error.status_code)

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request.state.request_id = uuid.uuid4().hex
        request_id.set(request.state.request_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as error:
            # Not logger.exception: the message and its causes can hold resume text.
            logger.error(
                "request_id=%s unhandled %s\n%s",
                request.state.request_id,
                type(error).__name__,
                "".join(traceback.format_tb(error.__traceback__)),
            )
            response = error_response(request, "INTERNAL", "Something went wrong on our side.")
        logger.info(
            "request_id=%s %s %s status=%s ms=%.0f",
            request.state.request_id,
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - started) * 1000,
        )
        response.headers["X-Request-ID"] = request.state.request_id
        return response

from fastapi import FastAPI, Request

from app.api.errors import error_response
from app.parsing import MAX_BYTES

# The file plus the multipart wrapping and, later, the job description.
MAX_BODY_BYTES = MAX_BYTES + 64 * 1024


def add_body_limit(app: FastAPI) -> None:
    """Refuse large uploads before reading them. Call before add_error_handling."""

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        if request.method == "POST":
            # The server never reads more than the declared length.
            length = request.headers.get("content-length", "")
            if not length.isdigit():
                return error_response(request, "VALIDATION_ERROR", "Missing Content-Length.", 411)
            if int(length) > MAX_BODY_BYTES:
                return error_response(request, "FILE_TOO_LARGE", "The file is larger than 5 MB.")
        return await call_next(request)

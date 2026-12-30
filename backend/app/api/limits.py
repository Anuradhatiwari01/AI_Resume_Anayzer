import hashlib
import hmac
import ipaddress
from datetime import UTC, datetime, time, timedelta

from fastapi import FastAPI, Request
from sqlalchemy.orm import Session

from app.api.errors import error_response
from app.db import repository
from app.errors import AppError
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


def client_address(request: Request, header: str) -> str:
    """The visitor's network address. An IPv6 user has a whole /64, so that counts as one."""
    address = (header and request.headers.get(header)) or (
        request.client.host if request.client else ""
    )
    try:
        parsed = ipaddress.ip_address(address.strip())
    except ValueError:
        return address
    if parsed.version == 6:
        return str(ipaddress.ip_network(f"{parsed}/64", strict=False))
    return str(parsed)


def _client_hash(request: Request, counter: str = "") -> str:
    settings = request.app.state.settings
    # Keyed with a secret, so the stored value cannot be turned back into an address.
    return hmac.new(
        settings.database_url.encode(),
        (counter + client_address(request, settings.client_ip_header)).encode(),
        hashlib.sha256,
    ).hexdigest()


def take_upload(request: Request, session: Session) -> None:
    """Count one analysis against the visitor's day, or refuse it."""
    settings = request.app.state.settings
    if repository.reserve_upload(session, _client_hash(request), settings.uploads_per_day):
        return
    now = datetime.now(UTC)
    midnight = datetime.combine(now.date() + timedelta(days=1), time(), UTC)
    raise AppError(
        "RATE_LIMITED",
        f"You have reached the limit of {settings.uploads_per_day} new reports a day. "
        "It resets at midnight UTC.",
        retry_after=int((midnight - now).total_seconds()) + 1,
    )


def excuse_upload(request: Request, session: Session) -> None:
    """Give back the upload taken for a file that was then rejected.

    Reading a bad file costs the server too, so only as many a day as there are uploads.
    """
    limit = request.app.state.settings.uploads_per_day
    if repository.reserve_upload(session, _client_hash(request, "rejected "), limit):
        repository.release_upload(session, _client_hash(request))

import hashlib
import re
from typing import Annotated

from fastapi import Header

from app.errors import AppError

TOKEN = re.compile(r"[A-Za-z0-9_-]{43,128}")  # 32 or more random bytes, URL-safe


def get_owner_hash(x_owner_token: Annotated[str | None, Header()] = None) -> str:
    """Who the reports belong to. Only the hash of the browser's token is kept."""
    if not x_owner_token or not TOKEN.fullmatch(x_owner_token):
        raise AppError("MISSING_OWNER_TOKEN", "The request has no valid owner token.")
    return hashlib.sha256(x_owner_token.encode()).hexdigest()

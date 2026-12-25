from typing import Literal

ErrorCode = Literal[
    "INVALID_FILE_TYPE",
    "FILE_TOO_LARGE",
    "UNREADABLE_FILE",
    "NO_TEXT_FOUND",
    "VALIDATION_ERROR",
    "MISSING_OWNER_TOKEN",
    "NOT_FOUND",
    "RATE_LIMITED",
    "INTERNAL",
]


class AppError(Exception):
    """A failure the user can be told about. The message is shown as it is."""

    def __init__(self, code: ErrorCode, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.code: ErrorCode = code
        self.message = message
        self.retry_after = retry_after  # seconds

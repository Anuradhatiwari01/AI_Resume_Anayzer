"""The id of the request being served, and how long each stage of it takes."""

import logging
import time
from contextvars import ContextVar

request_id: ContextVar[str] = ContextVar("request_id", default="-")

logger = logging.getLogger(__name__)


def log_stage(stage: str, started: float) -> float:
    """Log the time since `started` under the stage name. Returns now, to time the next one."""
    now = time.perf_counter()
    logger.info("request_id=%s stage=%s ms=%.0f", request_id.get(), stage, (now - started) * 1000)
    return now

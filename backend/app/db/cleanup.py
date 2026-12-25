"""Free hosting has no scheduler, so old rows are removed at start and during use."""

import logging
import time

from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.repository import purge_expired

logger = logging.getLogger(__name__)
INTERVAL_SECONDS = 3600


class Cleanup:
    def __init__(self, engine: Engine):
        self.engine = engine
        self.last_run: float | None = None

    def run_if_due(self) -> None:
        now = time.monotonic()
        if self.last_run is not None and now - self.last_run < INTERVAL_SECONDS:
            return
        self.last_run = now
        try:
            with Session(self.engine) as session:
                purge_expired(session)
        except SQLAlchemyError as error:
            logger.warning("cleanup failed: %s", type(error).__name__)

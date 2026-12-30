import logging
from typing import Literal

import psycopg
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.matching.semantic import ModelStatus, model_status

logger = logging.getLogger(__name__)
router = APIRouter()

DatabaseStatus = Literal["ok", "unavailable", "not_configured"]


class Health(BaseModel):
    status: Literal["ok"]
    database: DatabaseStatus
    model: ModelStatus


class Readiness(BaseModel):
    status: Literal["ok", "unavailable"]
    database: DatabaseStatus


def database_status(url: str | None) -> DatabaseStatus:
    if not url:
        return "not_configured"
    try:
        with psycopg.connect(url, connect_timeout=3) as connection:
            connection.execute("SELECT 1")
    except psycopg.Error as error:
        # Only the type: the message can contain connection details.
        logger.warning("database check failed: %s", type(error).__name__)
        return "unavailable"
    return "ok"


@router.get("/health")
def health(request: Request) -> Health:
    return Health(
        status="ok",
        database=database_status(request.app.state.settings.database_url),
        model=model_status(),
    )


# Not for the host's health check: a database outage would get a healthy server restarted.
@router.get("/ready", responses={503: {"model": Readiness}})
def ready(request: Request, response: Response) -> Readiness:
    database = database_status(request.app.state.settings.database_url)
    if database != "ok":
        response.status_code = 503
    return Readiness(status="ok" if database == "ok" else "unavailable", database=database)

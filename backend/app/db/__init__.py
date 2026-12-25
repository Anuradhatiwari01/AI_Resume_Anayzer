from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.errors import AppError


def sqlalchemy_url(url: str) -> str:
    """Hosts give "postgresql://"; SQLAlchemy needs to be told to use psycopg 3."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


def make_engine(url: str) -> Engine:
    # pre_ping: a free database drops idle connections when it sleeps.
    return create_engine(sqlalchemy_url(url), pool_pre_ping=True)


def get_session(request: Request) -> Iterator[Session]:
    engine = request.app.state.engine
    if engine is None:
        raise AppError("INTERNAL", "The server has no database configured.")
    with Session(engine) as session:
        yield session

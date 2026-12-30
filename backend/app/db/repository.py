"""All queries. Each read and delete is limited to one owner and ignores expired rows."""

import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Analysis, LlmUsage, UploadUsage
from app.schemas import Report

RETENTION = timedelta(days=30)


def _owned(owner_hash: str):
    return (Analysis.owner_hash == owner_hash, Analysis.expires_at > func.now())


def find_by_input(session: Session, owner_hash: str, input_hash: str) -> Report | None:
    row = session.scalar(
        select(Analysis).where(*_owned(owner_hash), Analysis.input_hash == input_hash)
    )
    return Report.model_validate(row.report) if row else None


def save(session: Session, report: Report, owner_hash: str, input_hash: str) -> uuid.UUID:
    """Store the report and return its id: the older one when this input was saved before."""
    values = {
        "id": report.id,
        "owner_hash": owner_hash,
        "input_hash": input_hash,
        "file_name": report.file_name,
        "job_title": report.job_title,
        "overall_score": report.overall_score,
        "score_type": report.score_type,
        "scoring_version": report.scoring_version,
        "report": report.model_dump(mode="json"),
        "created_at": report.created_at,
        "expires_at": report.created_at + RETENTION,
    }
    # A row with the same input (incomplete, expired or saved a moment ago) is replaced
    # but keeps its id, so links already given out still open.
    statement = insert(Analysis).values(values)
    new = statement.excluded
    keep_id = new.report.concat(func.jsonb_build_object("id", Analysis.id))
    statement = statement.on_conflict_do_update(
        index_elements=["owner_hash", "input_hash"],
        set_={**{name: new[name] for name in values if name != "id"}, "report": keep_id},
    )
    stored_id = session.scalar(statement.returning(Analysis.id))
    session.commit()
    return stored_id


def list_recent(
    session: Session, owner_hash: str, limit: int, before: tuple[datetime, uuid.UUID] | None = None
) -> list[Analysis]:
    """Newest first. `before` is the (created_at, id) of the last row already seen."""
    # The id settles ties, so a page boundary neither skips nor repeats a row.
    position = (Analysis.created_at, Analysis.id)
    query = select(Analysis).where(*_owned(owner_hash))
    if before:
        query = query.where(tuple_(*position) < before)
    return list(session.scalars(query.order_by(*(c.desc() for c in position)).limit(limit)))


def get(session: Session, owner_hash: str, analysis_id: uuid.UUID) -> Report | None:
    row = session.scalar(select(Analysis).where(*_owned(owner_hash), Analysis.id == analysis_id))
    return Report.model_validate(row.report) if row else None


def remove(session: Session, owner_hash: str, analysis_id: uuid.UUID) -> bool:
    statement = delete(Analysis).where(*_owned(owner_hash), Analysis.id == analysis_id)
    deleted = session.execute(statement.returning(Analysis.id)).first() is not None
    session.commit()
    return deleted


def purge_expired(session: Session) -> None:
    session.execute(delete(Analysis).where(Analysis.expires_at <= func.now()))
    session.execute(delete(UploadUsage).where(UploadUsage.day < _today()))
    session.commit()


def _today() -> date:
    return datetime.now(UTC).date()


def _reserve(session: Session, model, key: dict, limit: int) -> bool:
    """Add one to the counter at `key` unless it has reached the limit."""
    if limit <= 0:
        return False
    statement = insert(model).values(**key, requests=1)
    statement = statement.on_conflict_do_update(
        index_elements=list(key),
        set_={"requests": model.requests + 1},
        where=model.requests < limit,
    ).returning(model.requests)
    taken = session.execute(statement).first() is not None
    session.commit()
    return taken


def reserve_llm_request(session: Session, limit: int, day: date | None = None) -> bool:
    """Take one request from the day's budget (UTC). False when none is left."""
    return _reserve(session, LlmUsage, {"day": day or _today()}, limit)


def reserve_upload(session: Session, client_hash: str, limit: int, day: date | None = None) -> bool:
    """Count one analysis for one visitor (UTC day). False when they have none left."""
    key = {"day": day or _today(), "client_hash": client_hash}
    return _reserve(session, UploadUsage, key, limit)


def release_upload(session: Session, client_hash: str) -> None:
    """Undo one reserve_upload."""
    statement = update(UploadUsage).where(
        UploadUsage.day == _today(),
        UploadUsage.client_hash == client_hash,
        UploadUsage.requests > 0,
    )
    session.execute(statement.values(requests=UploadUsage.requests - 1))
    session.commit()

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CHAR, CheckConstraint, DateTime, Index, SmallInteger, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    owner_hash: Mapped[str] = mapped_column(CHAR(64))
    input_hash: Mapped[str] = mapped_column(CHAR(64))
    file_name: Mapped[str] = mapped_column(Text)
    job_title: Mapped[str | None] = mapped_column(Text)
    overall_score: Mapped[int] = mapped_column(SmallInteger)
    score_type: Mapped[str] = mapped_column(Text)
    scoring_version: Mapped[str] = mapped_column(Text)
    report: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("overall_score BETWEEN 0 AND 100", name="ck_analyses_score"),
        CheckConstraint("score_type IN ('job_match', 'resume_quality')", name="ck_analyses_type"),
        Index("ix_analyses_owner_created", "owner_hash", created_at.desc()),
        Index("uq_analyses_owner_input", "owner_hash", "input_hash", unique=True),
        Index("ix_analyses_expires", "expires_at"),
    )

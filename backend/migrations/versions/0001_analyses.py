"""Create the analyses table."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "analyses",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_hash", sa.CHAR(64), nullable=False),
        sa.Column("input_hash", sa.CHAR(64), nullable=False),
        sa.Column("file_name", sa.Text(), nullable=False),
        sa.Column("job_title", sa.Text(), nullable=True),
        sa.Column("overall_score", sa.SmallInteger(), nullable=False),
        sa.Column("score_type", sa.Text(), nullable=False),
        sa.Column("scoring_version", sa.Text(), nullable=False),
        sa.Column("report", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("overall_score BETWEEN 0 AND 100", name="ck_analyses_score"),
        sa.CheckConstraint(
            "score_type IN ('job_match', 'resume_quality')", name="ck_analyses_type"
        ),
    )
    op.create_index(
        "ix_analyses_owner_created", "analyses", ["owner_hash", sa.text("created_at DESC")]
    )
    op.create_index(
        "uq_analyses_owner_input", "analyses", ["owner_hash", "input_hash"], unique=True
    )
    op.create_index("ix_analyses_expires", "analyses", ["expires_at"])


def downgrade() -> None:
    op.drop_table("analyses")

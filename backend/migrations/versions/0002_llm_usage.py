"""Count the requests sent to the language model each day."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "llm_usage",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("requests", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_table("llm_usage")

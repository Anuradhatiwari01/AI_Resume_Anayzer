"""Count the analyses asked for from each network address each day."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "upload_usage",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("client_hash", sa.CHAR(64), primary_key=True),
        sa.Column("requests", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_table("upload_usage")

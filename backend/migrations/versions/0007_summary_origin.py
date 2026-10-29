"""Record how each summary entered the workspace."""

import sqlalchemy as sa
from alembic import op

revision = "0007_summary_origin"
down_revision = "0006_summaries"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("summaries", sa.Column("origin", sa.String(16), nullable=False, server_default="live"))


def downgrade() -> None:
    op.drop_column("summaries", "origin")

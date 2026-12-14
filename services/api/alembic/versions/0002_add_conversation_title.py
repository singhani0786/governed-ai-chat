"""add optional title to conversations

Revision ID: 0002_add_title
Revises: 0001_initial
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002_add_title"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "conversations",
        sa.Column("title", sa.String(length=100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("conversations", "title")

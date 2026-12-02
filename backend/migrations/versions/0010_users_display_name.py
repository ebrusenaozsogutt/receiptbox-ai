"""users.display_name: the optional first name shown on the home screen

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-02

Nullable, at most 40 characters (the service trims and checks it). Personal data: it is shown
only to its owner and is never part of anything sent to the AI provider.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("display_name", sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "display_name")

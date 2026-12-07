"""add_wishlist_notes_status_updated_at

Revision ID: 35fafb09b3c0
Revises: 92a5935b16e0
Create Date: 2026-12-07 10:23:21.093190

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "35fafb09b3c0"
down_revision: Union[str, Sequence[str], None] = "92a5935b16e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("wishlist_items", schema=None) as batch_op:
        batch_op.add_column(sa.Column("notes", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "status",
                sa.String(length=20),
                server_default=sa.text("'pending'"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("(CURRENT_TIMESTAMP)"),
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            batch_op.f("ck_wishlist_items_status_valid"),
            "status IN ('pending', 'purchased')",
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("wishlist_items", schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f("ck_wishlist_items_status_valid"), type_="check")
        batch_op.drop_column("updated_at")
        batch_op.drop_column("status")
        batch_op.drop_column("notes")

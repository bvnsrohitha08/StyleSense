"""add_product_color_and_aesthetic_tags

Revision ID: a7c4e91f2b80
Revises: 35fafb09b3c0
Create Date: 2026-12-08 22:20:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a7c4e91f2b80"
down_revision: Union[str, Sequence[str], None] = "35fafb09b3c0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("products", schema=None) as batch_op:
        batch_op.add_column(sa.Column("color", sa.String(length=60), nullable=True))
        batch_op.add_column(
            sa.Column(
                "aesthetic_tags",
                sa.JSON(),
                server_default=sa.text("'[]'"),
                nullable=False,
            )
        )
        batch_op.create_index(batch_op.f("ix_products_color"), ["color"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("products", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_products_color"))
        batch_op.drop_column("aesthetic_tags")
        batch_op.drop_column("color")

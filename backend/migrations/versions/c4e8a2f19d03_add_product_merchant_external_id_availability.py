"""add_product_merchant_external_id_availability

Revision ID: c4e8a2f19d03
Revises: b9d2f4e18a10
Create Date: 2026-12-09 00:40:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c4e8a2f19d03"
down_revision: Union[str, Sequence[str], None] = "b9d2f4e18a10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema with nullable normalized shopping provider columns."""
    with op.batch_alter_table("products", schema=None) as batch_op:
        batch_op.add_column(sa.Column("external_product_id", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("merchant", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("availability", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("price_max", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("price_precision", sa.String(length=32), nullable=True))
        batch_op.create_index(batch_op.f("ix_products_merchant"), ["merchant"], unique=False)
        batch_op.create_check_constraint(
            "price_max_nonnegative",
            "price_max IS NULL OR price_max >= 0",
        )
        batch_op.create_check_constraint(
            "price_precision_valid",
            "price_precision IS NULL OR price_precision IN ('exact', 'starting_from', 'range', 'unknown')",
        )
        batch_op.create_check_constraint(
            "availability_valid",
            "availability IS NULL OR availability IN ('in_stock', 'out_of_stock', 'unknown')",
        )
        batch_op.create_unique_constraint(
            "uq_products_merchant_external_id",
            ["merchant", "external_product_id"],
        )


def downgrade() -> None:
    """Downgrade normalized shopping provider columns safely."""
    with op.batch_alter_table("products", schema=None) as batch_op:
        batch_op.drop_constraint("uq_products_merchant_external_id", type_="unique")
        batch_op.drop_constraint("availability_valid", type_="check")
        batch_op.drop_constraint("price_precision_valid", type_="check")
        batch_op.drop_constraint("price_max_nonnegative", type_="check")
        batch_op.drop_index(batch_op.f("ix_products_merchant"))
        batch_op.drop_column("price_precision")
        batch_op.drop_column("price_max")
        batch_op.drop_column("availability")
        batch_op.drop_column("merchant")
        batch_op.drop_column("external_product_id")

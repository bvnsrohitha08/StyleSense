"""add_password_reset_and_token_version

Revision ID: b9d2f4e18a10
Revises: a7c4e91f2b80
Create Date: 2026-12-08 23:25:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b9d2f4e18a10"
down_revision: Union[str, Sequence[str], None] = "a7c4e91f2b80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add single-use hashed password reset columns and JWT token_version to users."""
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "token_version",
                sa.Integer(),
                server_default=sa.text("1"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column("password_reset_token_hash", sa.String(length=64), nullable=True)
        )
        batch_op.add_column(
            sa.Column("password_reset_expires_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.create_index(
            batch_op.f("ix_users_password_reset_token_hash"),
            ["password_reset_token_hash"],
            unique=False,
        )


def downgrade() -> None:
    """Remove password reset columns and token_version from users."""
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_users_password_reset_token_hash"))
        batch_op.drop_column("password_reset_expires_at")
        batch_op.drop_column("password_reset_token_hash")
        batch_op.drop_column("token_version")

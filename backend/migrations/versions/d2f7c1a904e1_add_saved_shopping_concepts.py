"""add_saved_shopping_concepts

Revision ID: d2f7c1a904e1
Revises: c4e8a2f19d03
Create Date: 2026-12-09 01:05:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d2f7c1a904e1"
down_revision: Union[str, Sequence[str], None] = "c4e8a2f19d03"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create saved_shopping_concepts table for user-owned concept bookmarks."""
    op.create_table(
        "saved_shopping_concepts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("concept_key", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column(
            "priority",
            sa.String(length=20),
            server_default=sa.text("'medium'"),
            nullable=False,
        ),
        sa.Column(
            "suggested_colors",
            sa.JSON(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.Column(
            "occasions",
            sa.JSON(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("search_keywords", sa.String(length=160), nullable=False),
        sa.Column("suggested_budget_min", sa.Integer(), nullable=True),
        sa.Column("suggested_budget_max", sa.Integer(), nullable=True),
        sa.Column(
            "currency",
            sa.String(length=3),
            server_default=sa.text("'INR'"),
            nullable=False,
        ),
        sa.Column(
            "compatible_item_ids",
            sa.JSON(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "priority IN ('high', 'medium', 'low')",
            name="saved_concept_priority_valid",
        ),
        sa.CheckConstraint(
            "suggested_budget_min IS NULL OR suggested_budget_min >= 0",
            name="saved_concept_budget_min_nonnegative",
        ),
        sa.CheckConstraint(
            "suggested_budget_max IS NULL OR suggested_budget_max >= 0",
            name="saved_concept_budget_max_nonnegative",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "concept_key", name="uq_saved_concepts_user_key"),
    )
    op.create_index(
        "ix_saved_shopping_concepts_user_id",
        "saved_shopping_concepts",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop saved_shopping_concepts table safely."""
    op.drop_index("ix_saved_shopping_concepts_user_id", table_name="saved_shopping_concepts")
    op.drop_table("saved_shopping_concepts")

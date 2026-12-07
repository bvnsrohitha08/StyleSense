"""Digital closet ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utc_now

if TYPE_CHECKING:
    from app.modules.auth.models import User
    from app.modules.preferences.models import Brand
    from app.modules.recommendations.models import OutfitItem


class ClothingItem(Base):
    """Wardrobe item owned by a specific user.

    Note:
        Prefer soft deletion (``is_active = False``) when an item is referenced
        by saved outfits; hard deletion is restricted by ``outfit_items``.
    """

    __tablename__ = "clothing_items"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_clothing_items_id_user_id"),
        Index("ix_clothing_items_user_id", "user_id"),
        Index("ix_clothing_items_user_category_active", "user_id", "category", "is_active"),
        Index("ix_clothing_items_user_color", "user_id", "color"),
        Index("ix_clothing_items_brand_id", "brand_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    subcategory: Mapped[str | None] = mapped_column(String(100), nullable=True)
    color: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fabric: Mapped[str | None] = mapped_column(String(100), nullable=True)
    brand_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("brands.id", ondelete="SET NULL"),
        nullable=True,
    )
    size: Mapped[str | None] = mapped_column(String(50), nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("1"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped[User] = relationship("User", back_populates="clothing_items")
    brand: Mapped[Brand | None] = relationship("Brand", back_populates="clothing_items")
    outfit_items: Mapped[list[OutfitItem]] = relationship(
        "OutfitItem",
        back_populates="clothing_item",
        passive_deletes="all",
        overlaps="outfit,outfit_items",
    )

"""AI outfit recommendations, outfit items, and feedback ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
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
    from app.modules.calendar.models import CalendarEvent
    from app.modules.closet.models import ClothingItem


class Outfit(Base):
    """Curated or AI-recommended outfit owned by a single user."""

    __tablename__ = "outfits"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_outfits_id_user_id"),
        Index("ix_outfits_user_id", "user_id"),
        Index("ix_outfits_user_occasion", "user_id", "occasion"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    occasion: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ai_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_saved: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("0"),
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

    user: Mapped[User] = relationship("User", back_populates="outfits")
    outfit_items: Mapped[list[OutfitItem]] = relationship(
        "OutfitItem",
        back_populates="outfit",
        cascade="all, delete-orphan",
        overlaps="clothing_item,outfit_items",
    )
    feedbacks: Mapped[list[OutfitFeedback]] = relationship(
        "OutfitFeedback",
        back_populates="outfit",
        cascade="all, delete-orphan",
        overlaps="outfit_feedbacks,user",
    )
    calendar_events: Mapped[list[CalendarEvent]] = relationship(
        "CalendarEvent",
        back_populates="outfit",
        cascade="all, delete-orphan",
        overlaps="calendar_events,user",
    )


class OutfitItem(Base):
    """Ownership-safe association between an outfit and a user's clothing item."""

    __tablename__ = "outfit_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["outfit_id", "user_id"],
            ["outfits.id", "outfits.user_id"],
            ondelete="CASCADE",
            name="fk_outfit_items_outfit_ownership",
        ),
        ForeignKeyConstraint(
            ["clothing_item_id", "user_id"],
            ["clothing_items.id", "clothing_items.user_id"],
            ondelete="RESTRICT",
            name="fk_outfit_items_clothing_ownership",
        ),
        Index("ix_outfit_items_user_id", "user_id"),
        Index("ix_outfit_items_clothing_item_id", "clothing_item_id"),
    )

    outfit_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clothing_item_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    outfit: Mapped[Outfit] = relationship(
        "Outfit",
        back_populates="outfit_items",
        overlaps="clothing_item,outfit_items",
    )
    clothing_item: Mapped[ClothingItem] = relationship(
        "ClothingItem",
        back_populates="outfit_items",
        overlaps="outfit,outfit_items",
    )


class OutfitFeedback(Base):
    """User rating (1-5) and optional comments for an owned outfit."""

    __tablename__ = "outfit_feedback"
    __table_args__ = (
        ForeignKeyConstraint(
            ["outfit_id", "user_id"],
            ["outfits.id", "outfits.user_id"],
            ondelete="CASCADE",
            name="fk_outfit_feedback_outfit_ownership",
        ),
        UniqueConstraint(
            "user_id",
            "outfit_id",
            name="uq_outfit_feedback_user_id_outfit_id",
        ),
        CheckConstraint("rating >= 1 AND rating <= 5", name="rating_range"),
        Index("ix_outfit_feedback_outfit_id", "outfit_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    outfit_id: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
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

    user: Mapped[User] = relationship(
        "User",
        back_populates="outfit_feedbacks",
        overlaps="feedbacks,outfit",
    )
    outfit: Mapped[Outfit] = relationship(
        "Outfit",
        back_populates="feedbacks",
        overlaps="outfit_feedbacks,user",
    )

"""Authentication module ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.db.base import Base, utc_now

if TYPE_CHECKING:
    from app.ai.rag.models import KnowledgeDocument
    from app.modules.assistant.models import Conversation
    from app.modules.calendar.models import CalendarEvent
    from app.modules.closet.models import ClothingItem
    from app.modules.preferences.models import Preference, UserBrand
    from app.modules.recommendations.models import Outfit, OutfitFeedback
    from app.modules.shopping.models import SavedShoppingConcept, WishlistItem
    from app.modules.style_dna.models import BodyAnalysis, StyleDNA, UserAesthetic


class User(Base):
    """Registered StyleSense user account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255, collation="NOCASE"),
        unique=True,
        index=True,
        nullable=False,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("1"),
        nullable=False,
    )
    token_version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default=text("1"),
        nullable=False,
    )
    password_reset_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        index=True,
        nullable=True,
    )
    password_reset_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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

    # Relationships ordered so dependent child records (calendar_events,
    # outfit_feedbacks, outfits/outfit_items) are removed before clothing_items.
    style_dna: Mapped[StyleDNA | None] = relationship(
        "StyleDNA",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    user_aesthetics: Mapped[list[UserAesthetic]] = relationship(
        "UserAesthetic",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    body_analyses: Mapped[list[BodyAnalysis]] = relationship(
        "BodyAnalysis",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    user_brands: Mapped[list[UserBrand]] = relationship(
        "UserBrand",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    preference: Mapped[Preference | None] = relationship(
        "Preference",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    calendar_events: Mapped[list[CalendarEvent]] = relationship(
        "CalendarEvent",
        back_populates="user",
        cascade="all, delete-orphan",
        overlaps="calendar_events,outfit",
    )
    outfit_feedbacks: Mapped[list[OutfitFeedback]] = relationship(
        "OutfitFeedback",
        back_populates="user",
        cascade="all, delete-orphan",
        overlaps="feedbacks,outfit",
    )
    outfits: Mapped[list[Outfit]] = relationship(
        "Outfit",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    clothing_items: Mapped[list[ClothingItem]] = relationship(
        "ClothingItem",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    conversations: Mapped[list[Conversation]] = relationship(
        "Conversation",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    wishlist_items: Mapped[list[WishlistItem]] = relationship(
        "WishlistItem",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    saved_shopping_concepts: Mapped[list[SavedShoppingConcept]] = relationship(
        "SavedShoppingConcept",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    knowledge_documents: Mapped[list[KnowledgeDocument]] = relationship(
        "KnowledgeDocument",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @validates("email")
    def _normalize_email(self, _key: str, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("Email address cannot be empty.")
        return normalized

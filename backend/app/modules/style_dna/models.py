"""Style DNA, aesthetics catalog, and body proportion analysis ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    JSON,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utc_now

if TYPE_CHECKING:
    from app.modules.auth.models import User


class StyleDNA(Base):
    """One-to-one Style DNA profile describing a user's fashion identity."""

    __tablename__ = "style_dna"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    user_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    preferred_colors: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    style_description: Mapped[str | None] = mapped_column(Text, nullable=True)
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

    user: Mapped[User] = relationship("User", back_populates="style_dna")


class Aesthetic(Base):
    """Shared catalog of fashion aesthetics (e.g., Minimalist, Streetwear)."""

    __tablename__ = "aesthetics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    user_aesthetics: Mapped[list[UserAesthetic]] = relationship(
        "UserAesthetic",
        back_populates="aesthetic",
        cascade="all, delete-orphan",
    )


class UserAesthetic(Base):
    """Association linking a user to their selected fashion aesthetics."""

    __tablename__ = "user_aesthetics"

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    aesthetic_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("aesthetics.id", ondelete="CASCADE"),
        primary_key=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped[User] = relationship("User", back_populates="user_aesthetics")
    aesthetic: Mapped[Aesthetic] = relationship(
        "Aesthetic",
        back_populates="user_aesthetics",
    )


class BodyAnalysis(Base):
    """Optional user-confirmed body proportion styling note and private image reference."""

    __tablename__ = "body_analyses"
    __table_args__ = (
        CheckConstraint(
            "image_url IS NULL OR consent_at IS NOT NULL",
            name="photo_requires_consent",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    proportion_summary: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )
    analysis_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_confirmed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("0"),
        nullable=False,
    )
    consent_at: Mapped[datetime | None] = mapped_column(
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

    user: Mapped[User] = relationship("User", back_populates="body_analyses")

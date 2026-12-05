"""Brands catalog, user brand associations, and clothing preference ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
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
    from app.modules.closet.models import ClothingItem
    from app.modules.shopping.models import Product


class Brand(Base):
    """Shared fashion brand catalog."""

    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    website: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    user_brands: Mapped[list[UserBrand]] = relationship(
        "UserBrand",
        back_populates="brand",
        cascade="all, delete-orphan",
    )
    clothing_items: Mapped[list[ClothingItem]] = relationship(
        "ClothingItem",
        back_populates="brand",
        passive_deletes=True,
    )
    products: Mapped[list[Product]] = relationship(
        "Product",
        back_populates="brand",
        passive_deletes=True,
    )


class UserBrand(Base):
    """Association linking a user to their preferred brands."""

    __tablename__ = "user_brands"

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    brand_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("brands.id", ondelete="CASCADE"),
        primary_key=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped[User] = relationship("User", back_populates="user_brands")
    brand: Mapped[Brand] = relationship("Brand", back_populates="user_brands")


class Preference(Base):
    """One-to-one fabric, fit, comfort, and budget preferences per user.

    Monetary budget values (``budget_min``, ``budget_max``) are stored as
    integers in minor currency units (e.g., paise for ``INR``).
    """

    __tablename__ = "preferences"
    __table_args__ = (
        CheckConstraint(
            "budget_min IS NULL OR budget_min >= 0",
            name="budget_min_nonnegative",
        ),
        CheckConstraint(
            "budget_max IS NULL OR budget_max >= 0",
            name="budget_max_nonnegative",
        ),
        CheckConstraint(
            "budget_min IS NULL OR budget_max IS NULL OR budget_max >= budget_min",
            name="budget_range_valid",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    preferred_fabrics: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    preferred_fit: Mapped[str | None] = mapped_column(String(100), nullable=True)
    comfort_preferences: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    budget_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    budget_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3),
        default="INR",
        server_default=text("'INR'"),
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

    user: Mapped[User] = relationship("User", back_populates="preference")

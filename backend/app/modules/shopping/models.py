"""Shopping recommendations and wishlist ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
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

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)


class Product(Base):
    """Shared shopping product catalog entry.

    Prices are stored in minor currency units (e.g., paise) and remain
    ``NULL`` when unknown rather than fabricating estimates. Duplicate
    catalog items are prevented via a unique ``product_url`` constraint.
    """

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price IS NULL OR price >= 0", name="price_nonnegative"),
        CheckConstraint("price_max IS NULL OR price_max >= 0", name="price_max_nonnegative"),
        CheckConstraint(
            "price_precision IS NULL OR price_precision IN ('exact', 'starting_from', 'range', 'unknown')",
            name="price_precision_valid",
        ),
        CheckConstraint(
            "availability IS NULL OR availability IN ('in_stock', 'out_of_stock', 'unknown')",
            name="availability_valid",
        ),
        UniqueConstraint(
            "merchant",
            "external_product_id",
            name="uq_products_merchant_external_id",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    brand_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("brands.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    external_product_id: Mapped[str | None] = mapped_column(
        String(160),
        nullable=True,
    )
    merchant: Mapped[str | None] = mapped_column(
        String(80),
        index=True,
        nullable=True,
    )
    availability: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price_precision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3),
        default="INR",
        server_default=text("'INR'"),
        nullable=False,
    )
    product_url: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    color: Mapped[str | None] = mapped_column(String(60), index=True, nullable=True)
    aesthetic_tags: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        server_default=text("'[]'"),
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

    brand: Mapped[Brand | None] = relationship("Brand", back_populates="products")
    wishlist_items: Mapped[list[WishlistItem]] = relationship(
        "WishlistItem",
        back_populates="product",
        cascade="all, delete-orphan",
    )


class WishlistItem(Base):
    """User shopping list / wishlist bookmark for a catalog product."""

    __tablename__ = "wishlist_items"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'purchased')",
            name="status_valid",
        ),
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    product_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default=text("'pending'"),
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

    user: Mapped[User] = relationship("User", back_populates="wishlist_items")
    product: Mapped[Product] = relationship("Product", back_populates="wishlist_items")


class SavedShoppingConcept(Base):
    """User-owned saved shopping idea / concept (distinct from real catalog Product bookmarks)."""

    __tablename__ = "saved_shopping_concepts"
    __table_args__ = (
        CheckConstraint(
            "priority IN ('high', 'medium', 'low')",
            name="saved_concept_priority_valid",
        ),
        CheckConstraint(
            "suggested_budget_min IS NULL OR suggested_budget_min >= 0",
            name="saved_concept_budget_min_nonnegative",
        ),
        CheckConstraint(
            "suggested_budget_max IS NULL OR suggested_budget_max >= 0",
            name="saved_concept_budget_max_nonnegative",
        ),
        UniqueConstraint("user_id", "concept_key", name="uq_saved_concepts_user_key"),
        Index("ix_saved_shopping_concepts_user_id", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    concept_key: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    priority: Mapped[str] = mapped_column(
        String(20),
        default="medium",
        server_default=text("'medium'"),
        nullable=False,
    )
    suggested_colors: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    occasions: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    search_keywords: Mapped[str] = mapped_column(String(160), nullable=False)
    suggested_budget_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    suggested_budget_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3),
        default="INR",
        server_default=text("'INR'"),
        nullable=False,
    )
    compatible_item_ids: Mapped[list[int]] = mapped_column(
        JSON,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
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

    user: Mapped[User] = relationship("User", back_populates="saved_shopping_concepts")

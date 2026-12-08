"""Central SQLAlchemy model registry for Alembic schema discovery.

Importing this module registers all 19 StyleSense ORM models onto
``Base.metadata`` without requiring AI libraries, Groq credentials, or
an active network connection.
"""

from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.db.base import Base
from app.modules.assistant.models import Conversation, Message
from app.modules.auth.models import User
from app.modules.calendar.models import CalendarEvent
from app.modules.closet.models import ClothingItem
from app.modules.preferences.models import Brand, Preference, UserBrand
from app.modules.recommendations.models import Outfit, OutfitFeedback, OutfitItem
from app.modules.shopping.models import Product, SavedShoppingConcept, WishlistItem
from app.modules.style_dna.models import Aesthetic, BodyAnalysis, StyleDNA, UserAesthetic

__all__ = [
    "Base",
    "User",
    "StyleDNA",
    "Aesthetic",
    "UserAesthetic",
    "BodyAnalysis",
    "Brand",
    "UserBrand",
    "Preference",
    "ClothingItem",
    "Outfit",
    "OutfitItem",
    "OutfitFeedback",
    "Conversation",
    "Message",
    "Product",
    "WishlistItem",
    "SavedShoppingConcept",
    "CalendarEvent",
    "KnowledgeDocument",
    "KnowledgeChunk",
]

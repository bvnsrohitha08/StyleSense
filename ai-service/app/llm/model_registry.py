"""Feature-to-model mapping for Groq-hosted models."""

"""Central model IDs used for text chat, vision, and embeddings."""

from app.config import AI_EMBEDDING_MODEL, GROQ_CHAT_MODEL, GROQ_VISION_MODEL

CHAT_MODEL = GROQ_CHAT_MODEL
VISION_MODEL = GROQ_VISION_MODEL
EMBEDDING_MODEL = AI_EMBEDDING_MODEL

"""Environment-backed configuration for the independent AI service."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

AI_SERVICE_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(AI_SERVICE_ROOT / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_CHAT_MODEL = os.getenv(
    "GROQ_CHAT_MODEL",
    "openai/gpt-oss-120b",
).strip()
GROQ_VISION_MODEL = os.getenv(
    "GROQ_VISION_MODEL",
    "qwen/qwen3.8-27b",
).strip()
GROQ_TIMEOUT_SECONDS = float(os.getenv("GROQ_TIMEOUT_SECONDS", "30"))
AI_SERVICE_SECRET = os.getenv("AI_SERVICE_SECRET", "").strip()
AI_EMBEDDING_MODEL = os.getenv(
    "AI_EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5",
).strip()
AI_EMBEDDING_DIMENSION = int(os.getenv("AI_EMBEDDING_DIMENSION", "384"))
VISION_MAX_IMAGE_BYTES = int(os.getenv("VISION_MAX_IMAGE_BYTES", str(5 * 1024 * 1024)))
VISION_ALLOWED_IMAGE_HOSTS = tuple(
    host.strip().lower().rstrip(".")
    for host in os.getenv("VISION_ALLOWED_IMAGE_HOSTS", "res.cloudinary.com").split(",")
    if host.strip()
)


def _service_path(name: str, default: Path) -> Path:
    configured = Path(os.getenv(name, str(default)))
    return (configured if configured.is_absolute() else AI_SERVICE_ROOT / configured).resolve()


RAG_INDEX_DIR = _service_path(
    "RAG_INDEX_DIR",
    AI_SERVICE_ROOT / "data" / "vector_store" / "shared",
)
RAG_DOCUMENTS_DIR = _service_path(
    "RAG_DOCUMENTS_DIR",
    AI_SERVICE_ROOT / "data" / "knowledge",
)
RAG_CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", "900"))
RAG_CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", "140"))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "5"))
RAG_MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.25"))
MAX_MESSAGE_CHARS = 4000
MAX_HISTORY_TURNS = 20

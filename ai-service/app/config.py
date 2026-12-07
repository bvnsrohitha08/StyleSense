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
GROQ_TIMEOUT_SECONDS = float(os.getenv("GROQ_TIMEOUT_SECONDS", "30"))
AI_SERVICE_SECRET = os.getenv("AI_SERVICE_SECRET", "").strip()
MAX_MESSAGE_CHARS = 4000
MAX_HISTORY_TURNS = 20

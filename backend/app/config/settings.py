"""Environment-backed settings for the Flask API."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_ROOT / ".env")


class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or SECRET_KEY
    CLIENT_URL = os.getenv("CLIENT_URL", "http://localhost:5173")
    AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://localhost:8000")
    AI_SERVICE_SECRET = os.getenv("AI_SERVICE_SECRET")
    AI_SERVICE_TIMEOUT_SECONDS = float(
        os.getenv("AI_SERVICE_TIMEOUT_SECONDS", "40")
    )

"""FastAPI application entry point for the StyleSense AI service."""

from fastapi import FastAPI

from app.api.fashion_assistant import router as assistant_router
from app.api.health import router as health_router

app = FastAPI(title="StyleSense AI Service", version="0.1.0")
app.include_router(health_router)
app.include_router(assistant_router)

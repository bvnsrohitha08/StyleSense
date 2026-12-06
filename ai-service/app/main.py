"""Standalone FastAPI application for StyleSense AI integrations."""

from fastapi import FastAPI

from app.api.fashion_assistant import router as assistant_router
from app.api.health import router as health_router


def create_app() -> FastAPI:
    application = FastAPI(
        title="StyleSense AI Service",
        version="0.1.0",
        description="Private Groq-backed fashion AI service, independent of mock-api.",
    )
    application.include_router(health_router)
    application.include_router(assistant_router)
    return application


app = create_app()

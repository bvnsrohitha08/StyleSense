
"""Standalone FastAPI application for StyleSense AI integrations."""

from fastapi import FastAPI

from app.api.fashion_assistant import router as assistant_router
from app.api.health import router as health_router
from app.api.knowledge_ingestion import router as knowledge_router
from app.api.outfit_recommendations import router as outfit_recommendations_router
from app.api.shopping_recommendation import router as shopping_recommendation_router
from app.api.vision import router as vision_router
from app.monitoring import setup_monitoring


def create_app() -> FastAPI:
    application = FastAPI(
        title="StyleSense AI Service",
        version="0.1.0",
        description=(
            "Private Groq-backed fashion AI service with shared fashion-knowledge RAG, "
            "independent of mock-api."
        ),
    )

    application.include_router(health_router)
    application.include_router(assistant_router)
    application.include_router(knowledge_router)
    application.include_router(outfit_recommendations_router)
    application.include_router(shopping_recommendation_router)
    application.include_router(vision_router)

    # Prometheus monitoring
    setup_monitoring(application)

    return application


app = create_app()

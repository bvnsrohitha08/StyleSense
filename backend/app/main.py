"""StyleSense FastAPI application entry point and lifespan configuration."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.db.model_registry  # noqa: F401 - register all 19 SQLAlchemy models on startup
from app.api.health import router as health_router
from app.api.router import api_router
from app.config import settings
from app.database import engine
from app.middleware.error_handlers import register_exception_handlers


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage FastAPI startup and clean database engine disposal on shutdown.

    Note:
        Schema creation and seeding are never executed automatically during
        startup; Alembic migrations remain the single authoritative mechanism.
    """
    yield
    engine.dispose()


def create_app() -> FastAPI:
    """Construct and configure the StyleSense FastAPI application."""
    application = FastAPI(
        title="StyleSense API",
        version=settings.app_version,
        description="Multimodal AI-powered fashion recommendation backend API.",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    allowed_origins = [
        origin for origin in settings.cors_origins if origin and origin != "*"
    ]
    if allowed_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
        )

    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(api_router)
    return application


app = create_app()

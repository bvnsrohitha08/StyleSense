
"""StyleSense FastAPI application entry point and lifespan configuration."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

import app.db.model_registry  # noqa: F401
from app.api.health import router as health_router
from app.api.router import api_router
from app.config import Settings, settings
from app.database import engine
from app.middleware.error_handlers import register_exception_handlers
from app.utils.logger import configure_logging, get_logger
from app.monitoring import setup_monitoring

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage startup logging and database engine disposal on shutdown."""
    runtime_settings: Settings = getattr(application.state, "settings", settings)
    logger.info(
        "Starting %s v%s (env=%s)",
        runtime_settings.app_name,
        runtime_settings.app_version,
        runtime_settings.app_env,
    )
    yield
    logger.info(
        "Shutting down %s; disposing database engine.",
        runtime_settings.app_name,
    )
    engine.dispose()


def create_app(runtime_settings: Settings | None = None) -> FastAPI:
    """Construct and configure the StyleSense FastAPI application."""
    active_settings = runtime_settings or settings

    configure_logging(active_settings.log_level)
    active_settings.validate_production_config()

    docs_url = "/docs" if active_settings.docs_enabled else None
    redoc_url = "/redoc" if active_settings.docs_enabled else None
    openapi_url = "/openapi.json" if active_settings.docs_enabled else None

    application = FastAPI(
        title="StyleSense API",
        version=active_settings.app_version,
        description="Multimodal AI-powered fashion recommendation backend API.",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )
    application.state.settings = active_settings

    # Security response headers
    @application.middleware("http")
    async def _add_security_headers(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy",
            "strict-origin-when-cross-origin",
        )
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        if active_settings.is_production:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response

    # Configure CORS
    allowed_origins = [
        origin
        for origin in active_settings.cors_origins
        if origin and origin != "*"
    ]

    if allowed_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
        )

    # Register exception handlers
    register_exception_handlers(application)

    # Register API routers
    application.include_router(health_router)
    application.include_router(api_router)

    # Prometheus monitoring
    setup_monitoring(application)

    return application


app = create_app()

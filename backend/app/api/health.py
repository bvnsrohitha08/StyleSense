"""Application liveness and database connectivity health endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.dependencies import get_db
from app.schemas.health import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return minimal application health status."""
    return HealthResponse(
        status="ok",
        service=f"{settings.app_name} API",
        version=settings.app_version,
    )


@router.get(
    "/health/database",
    response_model=DatabaseHealthResponse,
    responses={503: {"model": DatabaseHealthResponse}},
)
def get_database_health(db: Session = Depends(get_db)) -> DatabaseHealthResponse | JSONResponse:
    """Verify database connectivity with ``SELECT 1`` without leaking diagnostics."""
    try:
        result = db.execute(text("SELECT 1")).scalar_one()
        if result == 1:
            return DatabaseHealthResponse(status="ok", database="connected")
    except Exception:
        pass

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "unavailable", "database": "unavailable"},
    )

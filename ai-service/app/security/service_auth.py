"""Shared-secret authentication for internal backend-to-AI requests."""

import hmac

from fastapi import Header, HTTPException, status

from app.config import AI_SERVICE_SECRET


async def require_service_secret(
    x_ai_service_secret: str | None = Header(default=None),
) -> None:
    if not AI_SERVICE_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service authentication is not configured",
        )

    if not x_ai_service_secret or not hmac.compare_digest(
        x_ai_service_secret,
        AI_SERVICE_SECRET,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service credentials",
        )

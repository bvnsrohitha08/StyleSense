"""HTTP client for the internal FastAPI AI service."""

import requests

from app.config.settings import Settings


class AIServiceError(Exception):
    """Raised when the internal AI service cannot provide a response."""


def request_fashion_chat(payload: dict) -> dict[str, str]:
    if not Settings.AI_SERVICE_SECRET:
        raise AIServiceError("AI service authentication is not configured")

    url = f"{Settings.AI_SERVICE_URL.rstrip('/')}/assistant/chat"
    headers = {"X-AI-Service-Secret": Settings.AI_SERVICE_SECRET}

    try:
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=Settings.AI_SERVICE_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        body = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise AIServiceError("AI service request failed") from exc

    if not isinstance(body, dict) or not isinstance(body.get("reply"), str):
        raise AIServiceError("AI service returned an invalid response")

    return {"reply": body["reply"], "model": str(body.get("model", "unknown"))}

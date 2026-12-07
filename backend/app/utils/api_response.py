
from typing import Any


def success_response(
    data: Any = None,
    message: str = "Request successful"
) -> dict:
    """Create a consistent successful API response."""

    return {
        "success": True,
        "message": message,
        "data": data
    }

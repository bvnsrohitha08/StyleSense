"""Image validation and external storage integration helpers for wardrobe media."""

from __future__ import annotations

import os
import re
from urllib.parse import urlparse

from fastapi import status

from app.db.exceptions import InvalidDataError
from app.utils.api_error import APIError

ALLOWED_IMAGE_CONTENT_TYPES: frozenset[str] = frozenset(
    {"image/jpeg", "image/png", "image/webp"}
)
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MiB

_WINDOWS_DRIVE_RE = re.compile(r"^[a-zA-Z]:[\\/]")


def validate_image_url(image_url: str | None) -> str | None:
    """Validate that an image reference is a safe URI and not a local filesystem path."""
    if image_url is None:
        return None
    cleaned = image_url.strip()
    if not cleaned:
        return None

    if (
        _WINDOWS_DRIVE_RE.match(cleaned)
        or cleaned.startswith("/")
        or cleaned.startswith("\\")
        or cleaned.startswith("./")
        or cleaned.startswith("../")
        or ".." in cleaned.split("/")
    ):
        raise InvalidDataError("Local filesystem paths are not allowed for image_url.")

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in {"https", "http", "private"} or not parsed.netloc:
        raise InvalidDataError(
            "image_url must use http://, https://, or private:// with a valid host."
        )

    return cleaned


def validate_image_bytes(data: bytes, content_type: str | None) -> str:
    """Validate uploaded image size, MIME type, and file signature bytes."""
    normalized_type = (content_type or "").split(";")[0].strip().lower()
    if normalized_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise InvalidDataError(
            "Unsupported image type. Allowed types: image/jpeg, image/png, image/webp."
        )

    if not data:
        raise InvalidDataError("Uploaded image payload cannot be empty.")

    if len(data) > MAX_IMAGE_SIZE_BYTES:
        raise InvalidDataError(
            f"Image exceeds maximum allowed size of {MAX_IMAGE_SIZE_BYTES // (1024 * 1024)} MB."
        )

    if normalized_type == "image/jpeg" and not data.startswith(b"\xff\xd8\xff"):
        raise InvalidDataError("Uploaded file content does not match JPEG format.")
    if normalized_type == "image/png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise InvalidDataError("Uploaded file content does not match PNG format.")
    if normalized_type == "image/webp" and not (
        len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    ):
        raise InvalidDataError("Uploaded file content does not match WebP format.")

    return normalized_type


def is_image_storage_configured() -> bool:
    """Return True when external object/image storage credentials are configured."""
    return bool(
        os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
        and os.getenv("CLOUDINARY_API_KEY", "").strip()
        and os.getenv("CLOUDINARY_API_SECRET", "").strip()
    )


def upload_clothing_image(
    data: bytes,
    content_type: str | None,
    *,
    user_id: int,
    item_id: int,
) -> str:
    """Validate and upload a clothing item image to configured external storage."""
    _ = (user_id, item_id)
    validate_image_bytes(data, content_type)

    if not is_image_storage_configured():
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External image storage is not configured.",
            error_code="image_storage_not_configured",
        )

    raise APIError(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="External image storage client is not enabled in this environment.",
        error_code="image_storage_not_configured",
    )

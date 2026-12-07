"""Image validation, ownership authorization, and external storage helpers."""

from __future__ import annotations

import base64
import binascii
import os
import re
from urllib.parse import urlparse, urlsplit

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.exceptions import InvalidDataError, OwnershipViolationError
from app.modules.closet.models import ClothingItem
from app.modules.style_dna.models import BodyAnalysis
from app.utils.api_error import APIError

ALLOWED_IMAGE_CONTENT_TYPES: frozenset[str] = frozenset(
    {"image/jpeg", "image/png", "image/webp"}
)
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MiB
MAX_IMAGE_REFERENCE_CHARS = (MAX_IMAGE_SIZE_BYTES * 4 // 3) + 256

_WINDOWS_DRIVE_RE = re.compile(r"^[a-zA-Z]:[\\/]")

_IMAGE_SIGNATURES = {
    "image/jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
    "image/png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/webp": lambda data: len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
}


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

    if not _IMAGE_SIGNATURES[normalized_type](data):
        raise InvalidDataError(f"Uploaded file content does not match {normalized_type} format.")

    return normalized_type


def validate_vision_image_reference(image_url: str) -> str:
    """Validate an image reference before sending it to the standalone vision service.

    Accepts bounded JPEG/PNG/WebP data URLs or HTTPS URLs hosted on
    ``VISION_ALLOWED_IMAGE_HOSTS``. Rejects ``private://`` references, HTTP,
    embedded credentials, custom ports, fragments, and unapproved hosts.
    Note: remote HTTPS URL validation cannot verify remote byte size before fetch.
    """
    clean = image_url.strip()
    if not clean:
        raise InvalidDataError("image_url cannot be empty.")

    if clean.startswith("data:"):
        header, separator, encoded = clean.partition(",")
        mime_type = header[5:-7].lower() if header.lower().endswith(";base64") else ""
        if not separator or mime_type not in _IMAGE_SIGNATURES:
            raise InvalidDataError("Image data URL must use base64 JPEG, PNG, or WebP.")
        if len(clean) > MAX_IMAGE_REFERENCE_CHARS:
            raise InvalidDataError("Image data URL exceeds maximum allowed size (5 MB).")
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise InvalidDataError("Image data URL contains invalid base64.") from exc
        validate_image_bytes(raw, mime_type)
        return clean

    if clean.lower().startswith("private://"):
        raise InvalidDataError(
            "Private internal image references (private://) cannot be forwarded for external vision analysis."
        )

    try:
        parsed = urlsplit(clean)
        host = (parsed.hostname or "").lower().rstrip(".")
        port = parsed.port
    except ValueError as exc:
        raise InvalidDataError("image_url must be a valid HTTPS URL or image data URL.") from exc

    if (
        parsed.scheme.lower() != "https"
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or (port is not None and port != 443)
    ):
        raise InvalidDataError("Vision image URLs must use HTTPS without credentials or custom ports.")

    allowed_hosts = settings.vision_allowed_image_hosts
    if not any(host == allowed or host.endswith(f".{allowed}") for allowed in allowed_hosts):
        raise InvalidDataError("Image host is not permitted for vision analysis.")

    return clean


def authorize_user_image_reference(
    db: Session,
    user_id: int,
    image_url: str | None,
) -> str | None:
    """Validate format and enforce SQLite ownership/consent on user-supplied image references."""
    if image_url is None:
        return None
    cleaned = image_url.strip()
    if not cleaned:
        return None

    validated = validate_vision_image_reference(cleaned)

    if not validated.startswith("data:"):
        other_closet_owner = db.scalars(
            select(ClothingItem.user_id).where(
                ClothingItem.image_url == validated,
                ClothingItem.user_id != user_id,
            )
        ).first()
        if other_closet_owner is not None:
            raise OwnershipViolationError("Referenced image is owned by another user.")

        other_body_owner = db.scalars(
            select(BodyAnalysis.user_id).where(
                BodyAnalysis.image_url == validated,
                BodyAnalysis.user_id != user_id,
            )
        ).first()
        if other_body_owner is not None:
            raise OwnershipViolationError("Referenced body-analysis image is owned by another user.")

        unconfirmed_body = db.scalars(
            select(BodyAnalysis.id).where(
                BodyAnalysis.user_id == user_id,
                BodyAnalysis.image_url == validated,
                BodyAnalysis.user_confirmed.is_(False),
            )
        ).first()
        if unconfirmed_body is not None:
            raise InvalidDataError(
                "Body-analysis image must be confirmed by the user before external vision analysis."
            )

    return validated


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

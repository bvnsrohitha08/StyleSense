"""Validation for image references sent to Groq's vision endpoint."""

from __future__ import annotations

import base64
import binascii
from urllib.parse import urlsplit

from app.config import VISION_ALLOWED_IMAGE_HOSTS, VISION_MAX_IMAGE_BYTES

_IMAGE_SIGNATURES = {
    "image/jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
    "image/png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/webp": lambda data: len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
}
MAX_IMAGE_REFERENCE_CHARS = (VISION_MAX_IMAGE_BYTES * 4 // 3) + 256


def validate_image_reference(value: str) -> str:
    """Accept bounded image data URLs or HTTPS URLs from configured storage hosts."""
    clean = value.strip()
    if clean.startswith("data:"):
        _validate_data_url(clean)
        return clean

    try:
        parsed = urlsplit(clean)
        host = (parsed.hostname or "").lower().rstrip(".")
        port = parsed.port
    except ValueError as exc:
        raise ValueError("image_url must be a valid HTTPS URL or image data URL") from exc

    if (
        parsed.scheme.lower() != "https"
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or (port is not None and port != 443)
    ):
        raise ValueError("Remote image URLs must use HTTPS without credentials or custom ports")
    if not _host_is_allowed(host):
        raise ValueError("Remote image host is not in VISION_ALLOWED_IMAGE_HOSTS")
    return clean


def _validate_data_url(value: str) -> None:
    header, separator, encoded = value.partition(",")
    mime_type = header[5:-7].lower() if header.lower().endswith(";base64") else ""
    if not separator or mime_type not in _IMAGE_SIGNATURES:
        raise ValueError("Image data URL must be base64 JPEG, PNG, or WebP")
    if len(value) > MAX_IMAGE_REFERENCE_CHARS:
        raise ValueError("Image data URL exceeds the configured image-size limit")
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("Image data URL contains invalid base64") from exc
    if not image_bytes or len(image_bytes) > VISION_MAX_IMAGE_BYTES:
        raise ValueError("Image data URL is empty or exceeds the configured size limit")
    if not _IMAGE_SIGNATURES[mime_type](image_bytes):
        raise ValueError("Image bytes do not match the declared image MIME type")


def _host_is_allowed(host: str) -> bool:
    return any(
        host == allowed or host.endswith(f".{allowed}")
        for allowed in VISION_ALLOWED_IMAGE_HOSTS
    )

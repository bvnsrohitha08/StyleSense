"""Image validation, ownership authorization, and authenticated Cloudinary storage helpers."""

from __future__ import annotations

import base64
import binascii
import io
import os
import re
import time
from typing import NamedTuple
from urllib.parse import urlparse, urlsplit
import uuid

import cloudinary
import cloudinary.exceptions
import cloudinary.uploader
import cloudinary.utils
from fastapi import status
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings, settings
from app.db.exceptions import InvalidDataError, OwnershipViolationError
from app.modules.closet.models import ClothingItem
from app.modules.style_dna.models import BodyAnalysis
from app.utils.api_error import APIError
from app.utils.logger import get_logger

logger = get_logger("stylesense.storage")

ALLOWED_IMAGE_CONTENT_TYPES: frozenset[str] = frozenset(
    {"image/jpeg", "image/png", "image/webp"}
)
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MiB
MAX_IMAGE_REFERENCE_CHARS = (MAX_IMAGE_SIZE_BYTES * 4 // 3) + 256

_CONTENT_TYPE_TO_EXT: dict[str, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}

_EXT_TO_CONTENT_TYPE: dict[str, str] = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}

_WINDOWS_DRIVE_RE = re.compile(r"^[a-zA-Z]:[\\/]")
_MANAGED_CLOUDINARY_PATH_RE = re.compile(
    r"^(stylesense/(?:dev|prod|test)/closet/u\d+/[0-9a-f]{32})\.(jpg|jpeg|png|webp)$"
)
_MANAGED_URL_PREFIX = "private://cloudinary/"
_CLOUDINARY_UPLOAD_TIMEOUT_SECONDS = 15
_SIGNED_URL_TTL_SECONDS = 300

_IMAGE_SIGNATURES = {
    "image/jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
    "image/png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/webp": lambda data: len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
}


class CloudinaryConfig(NamedTuple):
    """Resolved Cloudinary credentials and environment namespace."""

    cloud_name: str
    api_key: str
    api_secret: str
    env_namespace: str


def _resolve_cloudinary_config() -> CloudinaryConfig:
    """Resolve Cloudinary configuration from centralized Settings (with env fallback)."""
    active_settings = get_settings()
    cloud_name = (
        active_settings.cloudinary_cloud_name or os.getenv("CLOUDINARY_CLOUD_NAME", "")
    ).strip()
    api_key = (
        active_settings.cloudinary_api_key or os.getenv("CLOUDINARY_API_KEY", "")
    ).strip()
    api_secret = (
        active_settings.cloudinary_api_secret or os.getenv("CLOUDINARY_API_SECRET", "")
    ).strip()

    raw_env = (active_settings.app_env or os.getenv("APP_ENV", "development")).strip().lower()
    if raw_env in {"production", "prod"}:
        env_namespace = "prod"
    elif raw_env == "test":
        env_namespace = "test"
    else:
        env_namespace = "dev"

    return CloudinaryConfig(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        env_namespace=env_namespace,
    )


def configure_cloudinary_client(cfg: CloudinaryConfig | None = None) -> CloudinaryConfig:
    """Initialize Cloudinary SDK defaults securely using centralized Settings."""
    resolved = cfg or _resolve_cloudinary_config()
    if resolved.cloud_name and resolved.api_key and resolved.api_secret:
        cloudinary.config(
            cloud_name=resolved.cloud_name,
            api_key=resolved.api_key,
            api_secret=resolved.api_secret,
            secure=True,
        )
    return resolved


def is_image_storage_configured() -> bool:
    """Return True when Cloudinary storage credentials are configured."""
    cfg = _resolve_cloudinary_config()
    return bool(cfg.cloud_name and cfg.api_key and cfg.api_secret)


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


def parse_managed_cloudinary_ref(image_url: str | None) -> tuple[str, str] | None:
    """Extract ``(public_id, format)`` only from StyleSense-managed closet image refs.

    Returns ``None`` for missing, external, or untrusted URLs so arbitrary targets are
    never passed to Cloudinary deletion or authenticated download helpers.
    """
    if not image_url or not isinstance(image_url, str):
        return None
    cleaned = image_url.strip()
    if not cleaned.startswith(_MANAGED_URL_PREFIX):
        return None

    rel_path = cleaned[len(_MANAGED_URL_PREFIX) :]
    match = _MANAGED_CLOUDINARY_PATH_RE.match(rel_path)
    if not match:
        return None

    return match.group(1), match.group(2)


def upload_clothing_image(
    data: bytes,
    content_type: str | None,
    *,
    user_id: int,
    item_id: int,
) -> str:
    """Validate and upload a clothing item image to private Cloudinary storage."""
    _ = item_id
    normalized_type = validate_image_bytes(data, content_type)
    expected_ext = _CONTENT_TYPE_TO_EXT[normalized_type]

    cfg = configure_cloudinary_client()
    if not (cfg.cloud_name and cfg.api_key and cfg.api_secret):
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External image storage is not configured.",
            error_code="image_storage_not_configured",
        )

    public_id = f"stylesense/{cfg.env_namespace}/closet/u{user_id}/{uuid.uuid4().hex}"

    try:
        result = cloudinary.uploader.upload(
            io.BytesIO(data),
            public_id=public_id,
            type="authenticated",
            resource_type="image",
            overwrite=False,
            unique_filename=False,
            use_filename=False,
            invalidate=True,
            timeout=_CLOUDINARY_UPLOAD_TIMEOUT_SECONDS,
            cloud_name=cfg.cloud_name,
            api_key=cfg.api_key,
            api_secret=cfg.api_secret,
            secure=True,
        )
    except cloudinary.exceptions.AuthorizationRequired as exc:
        logger.warning("Cloudinary authorization rejected upload for user_id=%s.", user_id)
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloudinary authentication failed while uploading image.",
            error_code="image_storage_auth_failed",
        ) from exc
    except cloudinary.exceptions.Error as exc:
        logger.warning("Cloudinary SDK error during upload for user_id=%s: %s", user_id, type(exc).__name__)
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Image upload to cloud storage failed. Please try again.",
            error_code="image_storage_upload_failed",
        ) from exc
    except Exception as exc:
        logger.warning("Unexpected error during Cloudinary upload for user_id=%s: %s", user_id, type(exc).__name__)
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to reach image storage provider. Please try again.",
            error_code="image_storage_unavailable",
        ) from exc

    uploaded_public_id = str(result.get("public_id") or public_id).strip()
    uploaded_format = str(result.get("format") or expected_ext).strip().lower()
    if uploaded_format == "jpeg":
        uploaded_format = "jpg"
    if uploaded_format not in _EXT_TO_CONTENT_TYPE:
        uploaded_format = expected_ext

    return f"{_MANAGED_URL_PREFIX}{uploaded_public_id}.{uploaded_format}"


def delete_managed_clothing_image(image_url: str | None) -> bool:
    """Best-effort delete of a StyleSense-managed Cloudinary asset.

    Returns ``True`` if Cloudinary confirmed deletion, ``False`` if skipped or failed.
    """
    parsed = parse_managed_cloudinary_ref(image_url)
    if parsed is None:
        return False

    public_id, _ = parsed
    cfg = configure_cloudinary_client()
    if not (cfg.cloud_name and cfg.api_key and cfg.api_secret):
        return False

    try:
        response = cloudinary.uploader.destroy(
            public_id,
            type="authenticated",
            resource_type="image",
            invalidate=True,
            cloud_name=cfg.cloud_name,
            api_key=cfg.api_key,
            api_secret=cfg.api_secret,
        )
        return str(response.get("result", "")).lower() in {"ok", "not found"}
    except Exception as exc:
        logger.warning(
            "Cloudinary cleanup failed for managed asset (%s): %s",
            public_id,
            type(exc).__name__,
        )
        return False


def fetch_managed_clothing_image_bytes(image_url: str | None) -> tuple[bytes, str]:
    """Fetch a private StyleSense-managed Cloudinary asset using a short-lived signed URL."""
    parsed = parse_managed_cloudinary_ref(image_url)
    if parsed is None:
        raise APIError(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clothing image asset was not found.",
            error_code="image_not_found",
        )

    public_id, fmt = parsed
    cfg = configure_cloudinary_client()
    if not (cfg.cloud_name and cfg.api_key and cfg.api_secret):
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External image storage is not configured.",
            error_code="image_storage_not_configured",
        )

    expires_at = int(time.time()) + _SIGNED_URL_TTL_SECONDS
    signed_url = cloudinary.utils.private_download_url(
        public_id,
        fmt,
        type="authenticated",
        resource_type="image",
        attachment=False,
        expires_at=expires_at,
        cloud_name=cfg.cloud_name,
        api_key=cfg.api_key,
        api_secret=cfg.api_secret,
        secure=True,
    )

    try:
        upstream = httpx.get(signed_url, timeout=15.0, follow_redirects=True)
    except httpx.HTTPError as exc:
        logger.warning("Failed fetching Cloudinary asset %s: %s", public_id, type(exc).__name__)
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to retrieve image from cloud storage.",
            error_code="image_storage_unavailable",
        ) from exc

    if upstream.status_code == 404:
        raise APIError(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clothing image asset was not found in cloud storage.",
            error_code="image_not_found",
        )
    if upstream.status_code in {401, 403}:
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Image storage authorization failed.",
            error_code="image_storage_auth_failed",
        )
    if upstream.status_code >= 400:
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to retrieve image from cloud storage.",
            error_code="image_storage_unavailable",
        )

    default_mime = _EXT_TO_CONTENT_TYPE.get(fmt, "application/octet-stream")
    upstream_ct = upstream.headers.get("content-type", "").split(";")[0].strip().lower()
    media_type = upstream_ct if upstream_ct in ALLOWED_IMAGE_CONTENT_TYPES else default_mime

    return upstream.content, media_type

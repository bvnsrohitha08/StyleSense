"""Development-only PBKDF2 password hashing and mock-signed HS256 JWT helpers."""

from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any

MOCK_JWT_SECRET = os.getenv(
    "MOCK_JWT_SECRET",
    "stylesense-dev-only-mock-jwt-signing-key-never-use-in-prod",
)
MOCK_JWT_ISSUER = "stylesense-mock-api"
MOCK_JWT_AUDIENCE = "stylesense-mock-frontend"
MOCK_JWT_TTL_SECONDS = 3600
SESSION_COOKIE_NAME = "stylesense_mock_session"


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"pbkdf2_sha256${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        scheme, salt_hex, digest_hex = stored_hash.split("$", 2)
    except ValueError:
        return False
    if scheme != "pbkdf2_sha256":
        return False
    salt = bytes.fromhex(salt_hex)
    expected = bytes.fromhex(digest_hex)
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return hmac.compare_digest(candidate, expected)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


class MockTokenError(Exception):
    """Raised when a mock JWT is missing, malformed, expired, or revoked."""


@dataclass(frozen=True, slots=True)
class MockTokenClaims:
    """Verified claims extracted from a mock-only JWT."""

    sub: str
    email: str
    jti: str
    exp: int


def create_mock_jwt(
    *,
    user_id: str,
    email: str,
    ttl_seconds: int = MOCK_JWT_TTL_SECONDS,
    secret: str = MOCK_JWT_SECRET,
) -> tuple[str, str]:
    """Create a development-only HS256 JWT and return ``(token, jti)``."""
    now = int(time.time())
    jti = secrets.token_hex(12)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "email": email,
        "iss": MOCK_JWT_ISSUER,
        "aud": MOCK_JWT_AUDIENCE,
        "iat": now,
        "exp": now + ttl_seconds,
        "jti": jti,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}", jti


def verify_mock_jwt(
    token: str,
    *,
    revoked_jtis: set[str] | None = None,
    secret: str = MOCK_JWT_SECRET,
) -> MockTokenClaims:
    """Validate signature, issuer, audience, expiry, and revocation for a mock JWT."""
    parts = token.split(".")
    if len(parts) != 3:
        raise MockTokenError("Invalid authentication token.")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    try:
        provided_sig = _b64url_decode(sig_b64)
    except Exception as exc:
        raise MockTokenError("Invalid authentication token.") from exc

    if not hmac.compare_digest(provided_sig, expected_sig):
        raise MockTokenError("Invalid authentication token.")

    try:
        header: dict[str, Any] = json.loads(_b64url_decode(header_b64))
        payload: dict[str, Any] = json.loads(_b64url_decode(payload_b64))
    except Exception as exc:
        raise MockTokenError("Malformed authentication token.") from exc

    if header.get("alg") != "HS256":
        raise MockTokenError("Unsupported token algorithm.")
    if payload.get("iss") != MOCK_JWT_ISSUER or payload.get("aud") != MOCK_JWT_AUDIENCE:
        raise MockTokenError("Invalid token issuer or audience.")

    exp = payload.get("exp")
    if not isinstance(exp, int) or exp < int(time.time()):
        raise MockTokenError("Authentication session has expired.")

    sub = payload.get("sub")
    email = payload.get("email")
    jti = payload.get("jti")
    if not isinstance(sub, str) or not isinstance(email, str) or not isinstance(jti, str):
        raise MockTokenError("Incomplete authentication token claims.")

    if revoked_jtis and jti in revoked_jtis:
        raise MockTokenError("Authentication session has been signed out.")

    return MockTokenClaims(sub=sub, email=email, jti=jti, exp=exp)

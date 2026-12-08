"""Pydantic v2 validation schemas for authentication and user profile endpoints."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_name(value: str) -> str:
    clean = value.strip()
    if not clean:
        raise ValueError("Name cannot be empty.")
    if len(clean) > 100:
        raise ValueError("Name must be at most 100 characters.")
    return clean


def _validate_and_normalize_email(value: str) -> str:
    normalized = value.strip().lower()
    if not normalized or len(normalized) > 255 or not _EMAIL_PATTERN.match(normalized):
        raise ValueError("A valid email address is required.")
    return normalized


def _validate_strong_password(value: str) -> str:
    if not value or not value.strip():
        raise ValueError("Password cannot be empty.")
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 bytes.")
    return value


class UserRegisterRequest(BaseModel):
    """Validated payload for registering a new user account."""

    model_config = ConfigDict(extra="forbid")

    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        return _validate_name(value)

    @field_validator("email")
    @classmethod
    def _clean_email(cls, value: str) -> str:
        return _validate_and_normalize_email(value)

    @field_validator("password")
    @classmethod
    def _validate_password(cls, value: str) -> str:
        return _validate_strong_password(value)


class UserLoginRequest(BaseModel):
    """Validated payload for user login."""

    model_config = ConfigDict(extra="forbid")

    email: str
    password: str = Field(min_length=1)

    @field_validator("email")
    @classmethod
    def _clean_email(cls, value: str) -> str:
        return _validate_and_normalize_email(value)


class UserProfileUpdateRequest(BaseModel):
    """Validated payload for updating the authenticated user's profile."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    email: str | None = None

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_name(value)

    @field_validator("email")
    @classmethod
    def _clean_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_and_normalize_email(value)

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> "UserProfileUpdateRequest":
        if self.name is None and self.email is None:
            raise ValueError("At least one field (name or email) must be provided.")
        return self


class ForgotPasswordRequest(BaseModel):
    """Validated payload for initiating a password reset email."""

    model_config = ConfigDict(extra="forbid")

    email: str

    @field_validator("email")
    @classmethod
    def _clean_email(cls, value: str) -> str:
        return _validate_and_normalize_email(value)


class PasswordResetRequest(BaseModel):
    """Validated payload for resetting a password with a single-use token."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=16, max_length=512)
    password: str
    confirm_password: str | None = None

    @field_validator("token")
    @classmethod
    def _clean_token(cls, value: str) -> str:
        clean = value.strip()
        if len(clean) < 16:
            raise ValueError("A valid password reset token is required.")
        return clean

    @field_validator("password")
    @classmethod
    def _validate_password(cls, value: str) -> str:
        return _validate_strong_password(value)

    @model_validator(mode="after")
    def _validate_confirmation(self) -> "PasswordResetRequest":
        if self.confirm_password is not None and self.confirm_password != self.password:
            raise ValueError("Passwords do not match.")
        return self


class TokenResponse(BaseModel):
    """JWT access token response payload."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int

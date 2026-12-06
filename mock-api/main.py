"""Standalone development-only FastAPI mock API for StyleSense frontend integration."""

from __future__ import annotations

from pathlib import Path
import sys

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

MOCK_DIR = Path(__file__).resolve().parent
if str(MOCK_DIR) not in sys.path:
    sys.path.insert(0, str(MOCK_DIR))

from auth import (  # noqa: E402
    MOCK_JWT_TTL_SECONDS,
    MockTokenError,
    SESSION_COOKIE_NAME,
    create_mock_jwt,
    verify_mock_jwt,
    verify_password,
)
from features import create_feature_router  # noqa: E402
from phase4c_features import create_phase4c_router  # noqa: E402
from state import MockUser, mock_state  # noqa: E402

ALLOWED_FRONTEND_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


class RegisterRequest(BaseModel):
    """Matches frontend authApi.js registerRequest payload."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    fullName: str | None = Field(default=None, min_length=1, max_length=100)
    full_name: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)

    @model_validator(mode="after")
    def _validate_fields(self) -> "RegisterRequest":
        resolved_name = self.fullName or self.full_name or self.name
        if not resolved_name:
            raise ValueError("fullName is required.")
        if "@" not in self.email:
            raise ValueError("A valid email address is required.")
        self.fullName = resolved_name
        self.email = self.email.strip().lower()
        return self


class LoginRequest(BaseModel):
    """Matches frontend authApi.js loginRequest payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    """Matches frontend authApi.js forgotPasswordRequest payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    email: str = Field(min_length=3, max_length=255)


class ResetPasswordRequest(BaseModel):
    """Matches frontend authApi.js resetPasswordRequest payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    token: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=6, max_length=128)


def _serialize_user(user: MockUser) -> dict[str, str]:
    return {
        "id": user.id,
        "name": user.full_name,
        "full_name": user.full_name,
        "fullName": user.full_name,
        "email": user.email,
    }


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=MOCK_JWT_TTL_SECONDS,
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        path="/",
    )


def _extract_cookie_token(request: Request) -> str | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    return token.strip() if token and token.strip() else None


def get_current_mock_user(request: Request) -> MockUser:
    """Validate the HttpOnly JWT session cookie and resolve the owning user."""
    token = _extract_cookie_token(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    try:
        claims = verify_mock_jwt(token, revoked_jtis=mock_state.revoked_jtis)
    except MockTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    user = mock_state.get_by_id(claims.sub)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session is no longer valid.",
        )
    return user


def create_mock_app() -> FastAPI:
    """Construct the standalone development-only mock FastAPI application."""
    application = FastAPI(
        title="StyleSense Mock API (Development Only)",
        version="0.1.0-mock",
        description="Standalone in-memory mock server matching provisional frontend auth contracts.",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_FRONTEND_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @application.exception_handler(HTTPException)
    async def _http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        msg = str(exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": msg, "message": msg, "error": msg},
        )

    @application.get("/health", tags=["Health"])
    def get_mock_health() -> dict[str, object]:
        """Identify mock mode clearly so it is never mistaken for the real backend."""
        return {
            "status": "ok",
            "mode": "mock",
            "mock": True,
            "service": "StyleSense Mock API",
            "warning": "Development-only in-memory mock server. Do not deploy publicly.",
        }

    @application.post("/api/auth/register", status_code=status.HTTP_201_CREATED, tags=["Auth"])
    def register(payload: RegisterRequest, response: Response) -> dict[str, object]:
        try:
            user = mock_state.register_user(
                full_name=payload.fullName or "StyleSense Member",
                email=payload.email,
                password=payload.password,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

        token, _ = create_mock_jwt(user_id=user.id, email=user.email)
        _set_session_cookie(response, token)
        return {"user": _serialize_user(user)}

    @application.post("/api/auth/login", tags=["Auth"])
    def login(payload: LoginRequest, response: Response) -> dict[str, object]:
        user = mock_state.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        token, _ = create_mock_jwt(user_id=user.id, email=user.email)
        _set_session_cookie(response, token)
        return {"user": _serialize_user(user)}

    @application.post("/api/auth/logout", tags=["Auth"])
    def logout(request: Request, response: Response) -> dict[str, str]:
        token = _extract_cookie_token(request)
        if token:
            try:
                claims = verify_mock_jwt(token, revoked_jtis=None)
                mock_state.revoked_jtis.add(claims.jti)
            except MockTokenError:
                pass
        _clear_session_cookie(response)
        return {"message": "Signed out successfully."}

    @application.get("/api/auth/profile", tags=["Auth"])
    def get_profile(current_user: MockUser = Depends(get_current_mock_user)) -> dict[str, object]:
        return {"user": _serialize_user(current_user)}

    @application.post("/api/auth/forgot-password", tags=["Auth"])
    def forgot_password(payload: ForgotPasswordRequest) -> dict[str, str]:
        # Simulates password reset in memory without sending real emails or leaking existence.
        mock_state.issue_reset_token(payload.email)
        return {
            "message": "If an account exists for that email address, password reset instructions have been sent."
        }

    @application.post("/api/auth/reset-password", tags=["Auth"])
    def reset_password(payload: ResetPasswordRequest) -> dict[str, str]:
        if payload.token == "expired":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This password reset link has expired. Please request a new one.",
            )
        if not mock_state.consume_reset_token(payload.token, payload.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This password reset link is invalid. Please request a new one.",
            )
        return {
            "message": "Your password has been updated. You can now sign in with your new password."
        }

    application.include_router(create_feature_router(get_current_mock_user))
    application.include_router(create_phase4c_router(get_current_mock_user))

    return application


app = create_mock_app()

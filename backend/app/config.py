"""Application and database configuration using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
import ipaddress
import json
from pathlib import Path
from typing import Annotated
from urllib.parse import urlparse

from pydantic import Field, computed_field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parent.parent

_INSECURE_JWT_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "replace-with-a-secure-random-secret-key",
        "changeme",
        "change-me",
        "secret",
        "dev-secret",
        "development-secret",
        "your-secret-key",
        "test-secret",
    }
)


def _is_local_or_loopback_host(hostname: str | None) -> bool:
    """Return True for localhost, *.localhost, loopback, or unspecified hostnames."""
    if not hostname:
        return False
    clean = hostname.strip().rstrip(".").lower()
    if clean == "localhost" or clean.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(clean)
        return ip.is_loopback or ip.is_unspecified
    except ValueError:
        return False


def _normalize_frontend_origin(
    raw_url: str,
    *,
    reject_local: bool,
    setting_name: str,
) -> str:
    """Validate and normalize a frontend origin URL without trusting request Host headers."""
    candidate = (raw_url or "").strip().rstrip("/")
    parsed = urlparse(candidate)
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(f"{setting_name} must be a valid http:// or https:// origin URL.")
    if reject_local and _is_local_or_loopback_host(parsed.hostname):
        raise ValueError(
            f"Production {setting_name} cannot target localhost or a loopback address."
        )
    return f"{parsed.scheme.lower()}://{parsed.netloc}"


def is_insecure_jwt_secret(secret: str | None, *, production: bool = False) -> bool:
    """Return True if a JWT secret is empty, a known placeholder, or too short for production."""
    clean = (secret or "").strip()
    if not clean or clean.lower() in _INSECURE_JWT_PLACEHOLDERS:
        return True
    if production and len(clean) < 32:
        return True
    return False


def resolve_sqlite_database_url(
    database_url: str,
    base_dir: Path = BACKEND_DIR,
    create_parent: bool = True,
) -> tuple[str, Path | None]:
    """Resolve a SQLite URL relative to ``base_dir`` and ensure parent directory exists.

    Returns a tuple of ``(normalized_url, resolved_file_path)``. For in-memory
    SQLite URLs or non-SQLite URLs, ``resolved_file_path`` is ``None``.
    """
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite"):
        return database_url, None

    db_target = url.database
    if not db_target or db_target == ":memory:":
        return database_url, None

    raw_path = Path(db_target)
    resolved_path = raw_path.resolve() if raw_path.is_absolute() else (base_dir / raw_path).resolve()

    if create_parent:
        resolved_path.parent.mkdir(parents=True, exist_ok=True)

    normalized_url = f"{url.drivername}:///{resolved_path.as_posix()}"
    return normalized_url, resolved_path


class Settings(BaseSettings):
    """Runtime settings for the StyleSense backend."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="StyleSense", alias="APP_NAME")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    enable_docs: bool | None = Field(default=None, alias="ENABLE_DOCS")
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"],
        alias="CORS_ORIGINS",
    )
    database_url: str = Field(
        default="sqlite:///./data/database/stylesense.db",
        alias="DATABASE_URL",
    )
    test_database_url: str | None = Field(default=None, alias="TEST_DATABASE_URL")
    database_echo: bool = Field(default=False, alias="DATABASE_ECHO")
    sqlite_busy_timeout_ms: int = Field(default=5000, ge=0, alias="SQLITE_BUSY_TIMEOUT_MS")
    jwt_secret_key: str = Field(default="", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=60,
        ge=1,
        le=10080,
        alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    ai_provider: str = Field(default="groq", alias="AI_PROVIDER")
    ai_api_key: str = Field(default="", alias="AI_API_KEY")
    ai_model: str = Field(default="llama-3.3-70b-versatile", alias="AI_MODEL")
    ai_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        alias="AI_BASE_URL",
    )
    ai_timeout_seconds: float = Field(
        default=20.0,
        ge=1.0,
        le=120.0,
        alias="AI_TIMEOUT_SECONDS",
    )
    cloudinary_cloud_name: str = Field(default="", alias="CLOUDINARY_CLOUD_NAME")
    cloudinary_api_key: str = Field(default="", alias="CLOUDINARY_API_KEY")
    cloudinary_api_secret: str = Field(default="", alias="CLOUDINARY_API_SECRET")
    ai_service_url: str = Field(
        default="http://127.0.0.1:8002",
        alias="AI_SERVICE_URL",
    )
    ai_service_secret: str = Field(default="", alias="AI_SERVICE_SECRET")
    ai_service_timeout_seconds: float = Field(
        default=30.0,
        ge=1.0,
        le=120.0,
        alias="AI_SERVICE_TIMEOUT_SECONDS",
    )
    vision_allowed_image_hosts: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["res.cloudinary.com"],
        alias="VISION_ALLOWED_IMAGE_HOSTS",
    )

    # Transactional password recovery email delivery (HTTPS API over port 443)
    email_provider: str = Field(default="brevo", alias="EMAIL_PROVIDER")
    email_api_key: str = Field(default="", alias="EMAIL_API_KEY")
    brevo_api_key: str = Field(default="", alias="BREVO_API_KEY")
    resend_api_key: str = Field(default="", alias="RESEND_API_KEY")
    email_from_address: str = Field(default="", alias="EMAIL_FROM_ADDRESS")
    email_from_name: str = Field(default="StyleSense", alias="EMAIL_FROM_NAME")
    email_timeout_seconds: float = Field(default=15.0, ge=1.0, le=60.0, alias="EMAIL_TIMEOUT_SECONDS")
    frontend_base_url: str = Field(default="", alias="FRONTEND_BASE_URL")
    password_reset_token_expire_minutes: int = Field(
        default=20,
        ge=5,
        le=60,
        alias="PASSWORD_RESET_TOKEN_EXPIRE_MINUTES",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                return [str(origin).strip() for origin in parsed if str(origin).strip()]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        raise ValueError("CORS_ORIGINS must be a comma-separated string or list of origins.")

    @field_validator("vision_allowed_image_hosts", mode="before")
    @classmethod
    def _parse_vision_hosts(cls, value: object) -> list[str]:
        if isinstance(value, str):
            return [h.strip().lower().rstrip(".") for h in value.split(",") if h.strip()]
        if isinstance(value, list):
            return [str(h).strip().lower().rstrip(".") for h in value if str(h).strip()]
        return ["res.cloudinary.com"]

    @model_validator(mode="after")
    def _ensure_database_directory(self) -> "Settings":
        resolve_sqlite_database_url(self.database_url, base_dir=BACKEND_DIR, create_parent=True)
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def resolved_database_url(self) -> str:
        """Database URL with relative SQLite paths resolved against ``backend/``."""
        normalized_url, _ = resolve_sqlite_database_url(
            self.database_url,
            base_dir=BACKEND_DIR,
            create_parent=True,
        )
        return normalized_url

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_path(self) -> Path | None:
        """Resolved filesystem path for file-based SQLite databases, else ``None``."""
        _, resolved_path = resolve_sqlite_database_url(
            self.database_url,
            base_dir=BACKEND_DIR,
            create_parent=True,
        )
        return resolved_path

    @property
    def is_sqlite(self) -> bool:
        """Whether the configured database backend is SQLite."""
        return make_url(self.resolved_database_url).drivername.startswith("sqlite")

    @property
    def is_memory_sqlite(self) -> bool:
        """Whether the configured database is an in-memory SQLite instance."""
        url = make_url(self.resolved_database_url)
        return url.drivername.startswith("sqlite") and (not url.database or url.database == ":memory:")

    @property
    def is_production(self) -> bool:
        """Whether the backend is configured for a production environment."""
        return self.app_env.strip().lower() in {"production", "prod"}

    @property
    def resolved_email_api_key(self) -> str:
        """Return configured transactional email API key across supported env names."""
        direct = (self.email_api_key or "").strip()
        if direct:
            return direct
        provider = (self.email_provider or "brevo").strip().lower()
        if provider == "resend":
            return (self.resend_api_key or "").strip()
        return (self.brevo_api_key or "").strip()

    @property
    def resolved_frontend_base_url(self) -> str:
        """Return trusted frontend origin for password reset links, never trusting Host headers."""
        candidate = (self.frontend_base_url or "").strip().rstrip("/")
        if candidate:
            return _normalize_frontend_origin(
                candidate,
                reject_local=self.is_production,
                setting_name="FRONTEND_BASE_URL",
            )

        for origin in self.cors_origins:
            try:
                return _normalize_frontend_origin(
                    origin,
                    reject_local=self.is_production,
                    setting_name="CORS_ORIGINS",
                )
            except ValueError:
                continue

        if self.is_production:
            raise ValueError(
                "Production requires FRONTEND_BASE_URL (or a non-local CORS_ORIGINS origin) "
                "to build password reset links; localhost fallback is not permitted."
            )

        return "http://localhost:5173"

    @property
    def docs_enabled(self) -> bool:
        """Whether interactive OpenAPI/Swagger documentation routes are enabled."""
        if self.enable_docs is not None:
            return self.enable_docs
        return not self.is_production

    def validate_production_config(self) -> None:
        """Validate required secrets and safety settings when running in production."""
        if not self.is_production:
            return

        if is_insecure_jwt_secret(self.jwt_secret_key, production=True):
            raise ValueError(
                "Production requires a strong non-placeholder JWT_SECRET_KEY "
                "(at least 32 characters)."
            )

        if not self.database_url.strip() or self.is_memory_sqlite:
            raise ValueError(
                "Production requires a persistent DATABASE_URL "
                "(in-memory SQLite is not permitted)."
            )

        for origin in self.cors_origins:
            if origin == "*":
                raise ValueError(
                    "Wildcard '*' in CORS_ORIGINS is not permitted in production."
                )
            parsed = urlparse(origin)
            if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
                raise ValueError(
                    "Every entry in CORS_ORIGINS must be a valid http:// or https:// origin."
                )

        # Fail fast if production lacks a non-local frontend origin for recovery URLs.
        _ = self.resolved_frontend_base_url


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()


settings = get_settings()

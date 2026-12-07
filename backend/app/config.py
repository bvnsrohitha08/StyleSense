"""Application and database configuration using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from typing import Annotated

from pydantic import Field, computed_field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parent.parent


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


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()


settings = get_settings()

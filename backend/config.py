"""Application configuration loaded from environment variables and backend/.env."""

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent
ENV_FILE_PATH = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Settings loaded from `backend/.env` and process environment variables."""

    app_name: str = "EstateFinder API"
    app_version: str = "1.0.0"

    # Database settings (read from environment / backend/.env; never hardcode credentials)
    mongodb_uri: str = Field(
        default="",
        validation_alias=AliasChoices("MONGODB_URI", "mongodb_uri"),
    )
    database_name: str = Field(
        default="real_estate_db",
        validation_alias=AliasChoices("DATABASE_NAME", "MONGODB_DB_NAME"),
    )
    mongodb_collection_name: str = Field(
        default="properties",
        validation_alias=AliasChoices("MONGODB_COLLECTION_NAME", "COLLECTION_NAME"),
    )
    users_collection_name: str = Field(
        default="users",
        validation_alias=AliasChoices("USERS_COLLECTION_NAME", "MONGODB_USERS_COLLECTION"),
    )
    wishlists_collection_name: str = Field(
        default="wishlists",
        validation_alias=AliasChoices("WISHLISTS_COLLECTION_NAME", "MONGODB_WISHLISTS_COLLECTION"),
    )
    enquiries_collection_name: str = Field(
        default="enquiries",
        validation_alias=AliasChoices("ENQUIRIES_COLLECTION_NAME", "MONGODB_ENQUIRIES_COLLECTION"),
    )

    # Public backend URL used when returning URLs for uploaded property photos
    public_base_url: str = Field(
        default="http://127.0.0.1:8001",
        validation_alias=AliasChoices("PUBLIC_BASE_URL", "BACKEND_PUBLIC_URL"),
    )

    # JWT Authentication settings (override JWT_SECRET_KEY in backend/.env before production)
    jwt_secret_key: str = Field(
        default="estatefinder-local-dev-secret-change-in-env",
        validation_alias=AliasChoices("JWT_SECRET_KEY", "SECRET_KEY"),
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Comma-separated list of allowed CORS origins for development
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def mongodb_db_name(self) -> str:
        """Backward-compatible alias for database_name."""
        return self.database_name

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache(maxsize=4)
def _load_settings(_env_mtime_ns: Optional[int]) -> Settings:
    """Cache Settings per backend/.env modification timestamp."""
    return Settings()


def get_settings() -> Settings:
    """Return Settings, automatically refreshing if backend/.env is modified."""
    try:
        env_mtime_ns: Optional[int] = (
            ENV_FILE_PATH.stat().st_mtime_ns if ENV_FILE_PATH.exists() else None
        )
    except OSError:
        env_mtime_ns = None
    return _load_settings(env_mtime_ns)

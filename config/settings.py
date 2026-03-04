"""
Centralised application settings loaded from environment variables.

Uses pydantic-settings so every config value is validated at startup.
A single `get_settings()` call (cached) is used everywhere — no global state.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Immutable, validated application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── AI Provider ─────────────────────────────────────
    gemini_api_key: str
    gemini_model: str = "gemini-2.0-flash"

    # ── App ─────────────────────────────────────────────
    app_env: str = "development"
    app_debug: bool = True
    app_port: int = 8000

    # ── Database ────────────────────────────────────────
    database_url: str = "sqlite:///./rayeva.db"

    # ── Logging ─────────────────────────────────────────
    log_level: str = "INFO"


@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance (reads .env once)."""
    return Settings()  # type: ignore[call-arg]

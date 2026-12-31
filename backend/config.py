"""Application configuration loaded from environment variables."""
from pathlib import Path
from typing import Optional

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project structure constants
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOG_DIR = PROJECT_ROOT / "logs"
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    LOCAL_IP: str = "127.0.0.1"
    LOG_LEVEL: str = "INFO"
    TIMEZONE: str = "America/Indiana/Indianapolis"

    # Optional second listener for trusted LAN installations.
    BAR_TLS_HOST: str | None = None
    BAR_TLS_PORT: int = 8444
    BAR_TLS_CERTFILE: Path | None = None
    BAR_TLS_KEYFILE: Path | None = None

    # TheCocktailDB — "1" = free tier, Patreon key = full access
    COCKTAILDB_API_KEY: str = "1"

    # Home Hub integration (Phase 3)
    HOME_HUB_URL: Optional[str] = None
    HOME_HUB_API_KEY: SecretStr | None = None


settings = Settings()

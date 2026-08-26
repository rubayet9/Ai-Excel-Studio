"""
AI Excel Studio — Application Configuration.

Uses pydantic-settings to load configuration from environment variables
and .env files with type validation.
"""

import os
from pathlib import Path
from typing import ClassVar

from pydantic_settings import BaseSettings, SettingsConfigDict


def _find_env_file() -> str:
    """Find .env file walking up from backend/ to project root."""
    current = Path(__file__).resolve().parent
    for _ in range(5):
        env_path = current / ".env"
        if env_path.exists():
            return str(env_path)
        current = current.parent
    return ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=_find_env_file(),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Application ---
    APP_ENV: str = "development"
    APP_NAME: str = "AI Excel Studio"
    APP_VERSION: str = "0.1.0"
    LOG_LEVEL: str = "INFO"
    MAX_UPLOAD_MB: int = 500

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./appdata/ai_excel_studio.db"

    # --- Server ---
    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000

    # --- CORS ---
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    # --- AI ---
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    # --- Google Maps & Places ---
    GOOGLE_MAPS_API_KEY: str = ""
    GOOGLE_PLACES_API_KEY: str = ""

    # --- Security ---
    SECRET_KEY: str = ""

    # --- Paths ---
    DATA_DIR: ClassVar[Path] = Path(
        os.environ.get(
            "AI_EXCEL_STUDIO_DATA",
            str(Path.home() / "AppData" / "Local" / "AIExcelStudio"),
        )
    )

    @property
    def projects_dir(self) -> Path:
        """Directory for project files."""
        path = self.DATA_DIR / "projects"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def cache_dir(self) -> Path:
        """Directory for cache files."""
        path = self.DATA_DIR / "cache"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def temp_dir(self) -> Path:
        """Directory for temporary files."""
        path = self.DATA_DIR / "temp"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def logs_dir(self) -> Path:
        """Directory for log files."""
        path = self.DATA_DIR / "logs"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def exports_dir(self) -> Path:
        """Directory for exported files."""
        path = self.DATA_DIR / "exports"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.APP_ENV == "development"


# Singleton settings instance
settings = Settings()

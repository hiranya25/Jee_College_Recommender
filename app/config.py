"""Application configuration, loaded from environment variables / .env file."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Central application settings.

    All values can be overridden via environment variables or a `.env`
    file in the project root, e.g. CUTOFF_FILE=cutoffs_2026.xlsx.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "JEE College & Branch Recommendation Portal"
    app_version: str = "1.0.0"
    debug: bool = False

    # Data: swapping cutoff_file to a new Excel filename with the same
    # 7-column schema is the only change needed to use a new dataset.
    data_dir: Path = BASE_DIR / "data"
    cutoff_file: str = "cutoffs_2025.xlsx"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS - comma-separated origins, "*" allows all (fine for local/dev use)
    cors_origins: str = "*"

    # Logging
    log_level: str = "INFO"

    @property
    def cutoff_path(self) -> Path:
        return self.data_dir / self.cutoff_file


settings = Settings()

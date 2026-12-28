"""Application configuration. Strictly advisory-only: zero broker or order-execution credentials."""
from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "gravity_intelligence.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Gravity Investment Intelligence Platform"
    app_version: str = "1.0.0"
    app_env: str = "development"
    market_timezone: str = "Asia/Kolkata"
    default_market: str = "INDIA_NSE_BSE"

    # Supports both PostgreSQL (+ TimescaleDB in prod) and zero-config SQLite locally
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH}"

    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:4173"
    data_mode: str = "BASELINE"

    # Optional LLM enhancement for AI Chat (platform operates fully grounded without it)
    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"

    # Operational boundary constants (immutable)
    advisory_only: bool = True
    broker_integration_enabled: bool = False
    trade_execution_enabled: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

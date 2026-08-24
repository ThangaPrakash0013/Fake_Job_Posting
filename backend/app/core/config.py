"""
Application configuration, loaded from environment variables (see .env.example).
Never hardcode secrets here — all sensitive values come from the environment.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Fake Job Posting Detection API"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api"

    # Database — defaults to a local SQLite file so the API can run without
    # Docker/Postgres for quick local development; docker-compose overrides
    # this with a real PostgreSQL DATABASE_URL.
    DATABASE_URL: str = "sqlite:///./fake_job_detector.db"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # Request limits (security)
    MAX_TEXT_FIELD_LENGTH: int = 20000
    MAX_REQUEST_BODY_BYTES: int = 300_000

    # URL analysis feature (optional, advanced)
    ENABLE_URL_ANALYSIS: bool = True
    URL_FETCH_TIMEOUT_SECONDS: float = 8.0
    URL_FETCH_MAX_BYTES: int = 2_000_000

    # ML artifacts
    ML_ARTIFACTS_DIR: str = "app/ml/artifacts"

    # Logging
    LOG_LEVEL: str = "INFO"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

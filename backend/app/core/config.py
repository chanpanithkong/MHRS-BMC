from functools import lru_cache
import os
import tempfile
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Mekong Pavilion Venues — EMRS"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    TIMEZONE: str = "Asia/Phnom_Penh"

    DATABASE_URL: str = "postgresql+asyncpg://emrs_app:emrs_secret_2026@postgres:5432/emrs"
    REDIS_URL: str = "redis://redis:6379/0"

    JWT_SECRET_KEY: str = "emrs-change-me-super-secret-jwt-key-2026-cambodia-64chars-min"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    GLOBAL_EXCHANGE_RATE_KHR: int = 4100
    DEFAULT_DEPOSIT_PCT: int = 30
    DEFAULT_GHOST_RELEASE_MINS: int = 15

    KHQR_MODE: str = "sandbox"  # sandbox | production
    BAKONG_MERCHANT_ID: str = "mekong_pavilion@bkrt"
    BAKONG_API_TOKEN: str = ""

    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = "emrs-telegram-webhook-secret-2026"

    MINIO_ENDPOINT: str = "http://minio:9000"
    MINIO_PUBLIC_ENDPOINT: str = "http://localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin123"
    MINIO_BUCKET: str = "emrs-attachments"

    BACKUP_DIR: str = "/backups"
    LOCAL_UPLOAD_DIR: str = os.path.join(tempfile.gettempdir(), "emrs_uploads")

    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001,http://localhost:8080,http://localhost:8081"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

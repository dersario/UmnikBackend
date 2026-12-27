from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "СППР ВП API"
    app_version: str = "0.1.0"
    debug: bool = False

    # Database (PostgreSQL 16 + PostGIS)
    database_url: str = "postgresql+asyncpg://sppr:sppr_password@db:5432/sppr_vp"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Security / JWT
    jwt_secret_key: str = Field(
        default="change-me-in-production-super-secret-key-32bytes",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Initial seed admin account
    seed_admin_username: str = "admin"
    seed_admin_password: str = "admin123"
    seed_admin_full_name: str = "Системный администратор"
    seed_admin_email: str = "admin@sppr-vp.local"


@lru_cache
def get_settings() -> Settings:
    return Settings()

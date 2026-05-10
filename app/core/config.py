from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.db"
    redis_url: str = "redis://localhost:6379/0"

    minio_endpoint: str = "minio:9000"
    minio_presigned_endpoint: str = "localhost:9000"
    minio_access_key: str = "replace-me-minio-access-key"
    minio_secret_key: str = "replace-me-minio-secret-key"
    minio_secure: bool = False
    minio_region: str = "us-east-1"
    originals_bucket: str = "originals"
    cogs_bucket: str = "cogs"
    signed_upload_ttl_seconds: int = Field(default=3600, ge=1)

    titiler_url: str = "http://titiler:8000"

    jwt_secret: str = "dev-secret-key-for-local-testing-only"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=60, ge=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()

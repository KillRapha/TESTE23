from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


_DEFAULT_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$3HrzcIIT7Fl6uV3USefnaw$"
    "gEMeuw750IxWX14U7jVAvtjXEVPKs85Vje4X070j7ik"
)
_DEFAULT_JWT_SECRET = "development-only-change-this-secret-before-production"


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "PlanilhaFlow API"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./data/planilhaflow.db"
    migration_database_url: str | None = None
    auto_create_tables: bool = True
    auto_seed_layouts: bool = True

    app_username: str = "admin"
    app_password_hash: str = _DEFAULT_PASSWORD_HASH
    jwt_secret: SecretStr = SecretStr(_DEFAULT_JWT_SECRET)
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "planilhaflow-api"
    access_token_minutes: int = Field(default=480, ge=5, le=1440)
    direct_token_minutes: int = Field(default=5, ge=1, le=30)
    login_rate_limit_attempts: int = Field(default=5, ge=3, le=100)
    login_rate_limit_window_seconds: int = Field(default=300, ge=30, le=86400)

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    max_upload_size_mb: int = Field(default=50, ge=1, le=1024)
    max_files_per_batch: int = Field(default=20, ge=1, le=200)
    max_issues_per_file: int = Field(default=500, ge=1, le=10000)
    preview_rows: int = Field(default=25, ge=1, le=500)
    allowed_extensions: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [".txt", ".csv", ".dat"]
    )

    storage_backend: Literal["local", "s3"] = "local"
    local_storage_path: Path = Path("./data/storage")
    retain_original_files: bool = True
    s3_bucket: str | None = None
    s3_endpoint_url: str | None = None
    s3_region: str = "auto"
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None

    @field_validator("cors_origins", "allowed_extensions", mode="before")
    @classmethod
    def parse_csv_list(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("allowed_extensions")
    @classmethod
    def normalize_extensions(cls, value: list[str]) -> list[str]:
        return [
            item.lower() if item.startswith(".") else f".{item.lower()}"
            for item in value
        ]

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.environment != "production":
            return self

        secret = self.jwt_secret.get_secret_value()
        if secret == _DEFAULT_JWT_SECRET or len(secret) < 32:
            raise ValueError(
                "JWT_SECRET must be changed and contain at least 32 characters in production"
            )
        if self.app_password_hash == _DEFAULT_PASSWORD_HASH:
            raise ValueError("APP_PASSWORD_HASH must be changed in production")
        if not self.app_password_hash.startswith("$argon2"):
            raise ValueError("APP_PASSWORD_HASH must be an Argon2 hash")
        if self.database_url.casefold().startswith("sqlite"):
            raise ValueError("DATABASE_URL must use PostgreSQL in production")
        if self.auto_create_tables:
            raise ValueError("AUTO_CREATE_TABLES must be false in production")
        if self.auto_seed_layouts:
            raise ValueError("AUTO_SEED_LAYOUTS must be false in production")
        if any(
            origin == "*" or "localhost" in origin.casefold()
            for origin in self.cors_origins
        ):
            raise ValueError("CORS_ORIGINS must contain only production HTTPS origins")
        if any(
            not origin.casefold().startswith("https://")
            for origin in self.cors_origins
        ):
            raise ValueError("CORS_ORIGINS must use HTTPS in production")
        if self.storage_backend == "local":
            raise ValueError(
                "Local storage is ephemeral in most cloud platforms; "
                "use STORAGE_BACKEND=s3 in production"
            )
        if not self.s3_bucket:
            raise ValueError("S3_BUCKET is required in production")
        if self.s3_access_key_id is None or self.s3_secret_access_key is None:
            raise ValueError("S3 access credentials are required in production")
        return self

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def effective_migration_database_url(self) -> str:
        return self.migration_database_url or self.database_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

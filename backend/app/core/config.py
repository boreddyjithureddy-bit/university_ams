from functools import lru_cache
import secrets

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "University AMS"
    environment: str = "development"
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    data_encryption_key: str | None = None
    access_token_minutes: int = 60
    database_url: str = "sqlite:///./university_ams.db"
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None
    cors_origins: str = "http://127.0.0.1:8000,http://localhost:8000"
    upload_dir: str = "uploads"
    max_upload_mb: int = 10
    max_failed_logins: int = 5
    lockout_minutes: int = 15
    public_url: str = "http://localhost:8000"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def validate_deployment_settings(self):
        if self.database_url.startswith("mysql://"):
            self.database_url = self.database_url.replace("mysql://", "mysql+pymysql://", 1)
        if self.environment.lower() != "development":
            if "secret_key" not in self.model_fields_set or len(self.secret_key) < 32:
                raise ValueError("Set SECRET_KEY to a stable, random value of at least 32 characters")
            if not self.database_url.startswith("mysql+pymysql://"):
                raise ValueError("Non-development deployments must use the configured MySQL database")
        if not 5 <= self.access_token_minutes <= 1440:
            raise ValueError("ACCESS_TOKEN_MINUTES must be between 5 and 1440")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

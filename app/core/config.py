from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Lead-to-CRM Automation"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"

    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/lead_crm"
    )
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = "development-only-change-me-before-deployment"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_security_settings(self):
        if self.APP_ENV.lower() == "production":
            if (
                len(self.SECRET_KEY) < 32
                or self.SECRET_KEY.startswith(("development-", "replace-with-"))
            ):
                raise ValueError(
                    "Production requires a generated SECRET_KEY of at least 32 characters."
                )
        if self.ACCESS_TOKEN_EXPIRE_MINUTES < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

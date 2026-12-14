from functools import lru_cache
from typing import Literal

from pydantic import Field, PositiveInt, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str
    API_VERSION: str = Field("1.0")
    ENVIRONMENT: Literal["LOCAL", "PROD"] = Field("LOCAL")
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO"
    )
    REFRESH_TOKEN_EXPIRE_DAYS: PositiveInt
    ACCESS_TOKEN_EXPIRE_MINUTES: PositiveInt
    JWT_ALG: str
    JWT_SECRET: SecretStr

    @field_validator("LOG_LEVEL", mode="before")
    @classmethod
    def normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

@lru_cache
def get_settings() -> Settings:
    return Settings()

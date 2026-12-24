from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://payments:payments@localhost:5432/payments"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    api_key: SecretStr = SecretStr("change-me")
    log_level: str = "INFO"
    webhook_timeout_seconds: float = 5.0
    outbox_poll_interval_seconds: float = 1.0
    payment_min_delay_seconds: float = 2.0
    payment_max_delay_seconds: float = 5.0
    payment_success_probability: float = Field(default=0.9, ge=0, le=1)
    retry_max_attempts: int = Field(default=3, ge=1)
    retry_base_delay_seconds: float = Field(default=1.0, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

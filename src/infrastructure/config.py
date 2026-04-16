from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _read_secret(path: str | None) -> str | None:
    if not path:
        return None
    return Path(path).read_text().strip()


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_nested_delimiter="__", extra="ignore")

    api_key: str = Field(default="dev-api-key")
    api_key_file: str | None = Field(default=None)

    postgres_user: str = Field(default="payments")
    postgres_password: str = Field(default="payments")
    postgres_password_file: str | None = Field(default=None)
    postgres_host: str = Field(default="postgres")
    postgres_port: int = Field(default=5432)
    postgres_db: str = Field(default="payments")

    rabbitmq_url: str = Field(default="amqp://guest:guest@rabbitmq:5672/")
    log_level: str = Field(default="INFO")

    @model_validator(mode="after")
    def _load_secret_files(self) -> "AppSettings":
        if v := _read_secret(self.api_key_file):
            self.api_key = v
        if v := _read_secret(self.postgres_password_file):
            self.postgres_password = v
        return self

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()

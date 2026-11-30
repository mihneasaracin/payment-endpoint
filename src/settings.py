from typing import ClassVar

from pydantic import PostgresDsn
from pydantic_settings import BaseSettings as PydanticBaseSettings
from pydantic_settings import SettingsConfigDict


class BaseSettings(PydanticBaseSettings):
    """Base for every settings class: values come from ``APP__*`` env vars or the ``.env`` file"""

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_prefix="APP__",
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore",
        frozen=True,
    )


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP__DATABASE__")

    dsn: PostgresDsn
    """SQLAlchemy URL of the database, e.g. ``postgresql+psycopg://user:password@host:5432/payments``"""

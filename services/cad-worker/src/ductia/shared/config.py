"""Shared application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Ductia backend."""

    model_config = SettingsConfigDict(
        env_prefix="DUCTIA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ductia"
    version: str = "0.1.0"
    env: str = "development"

    # CAD security limits (defaults: 25 MiB and 200k DXF entities)
    max_dxf_size_bytes: int = 25 * 1024 * 1024
    max_dxf_entities: int = 200_000


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()

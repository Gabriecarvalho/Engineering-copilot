from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Engineering Copilot API"
    storage_path: Path = Path("storage")
    max_upload_size_mb: int = Field(default=50, ge=1, le=500)
    database_url: str = (
        "postgresql+psycopg://engineering_copilot:"
        "local-development-only@localhost:5432/engineering_copilot"
    )

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()

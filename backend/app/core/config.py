from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Engineering Copilot API"
    storage_path: Path = Path("storage")
    embedding_model_path: Path = Path("models/multilingual-e5-small")
    max_upload_size_mb: int = Field(default=50, ge=1, le=500)
    chunk_size_chars: int = Field(default=1200, ge=200, le=5000)
    chunk_overlap_chars: int = Field(default=150, ge=0, le=1000)
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_timeout_seconds: int = Field(default=120, ge=1, le=600)
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    database_url: str = (
        "postgresql+psycopg://engineering_copilot:"
        "local-development-only@localhost:5432/engineering_copilot"
    )

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @model_validator(mode="after")
    def validate_chunk_overlap(self) -> "Settings":
        if self.chunk_overlap_chars >= self.chunk_size_chars:
            raise ValueError("chunk_overlap_chars must be smaller than chunk_size_chars")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

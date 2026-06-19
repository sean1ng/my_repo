"""Central configuration loaded from environment variables."""

from __future__ import annotations

from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    project_root: Path = Path(__file__).resolve().parents[2]

    # ── Database ──
    database_url: str = (
        "postgresql+psycopg://drainage:drainage123@localhost:5432/drainage_design"
    )
    database_url_sync: str = (
        "postgresql://drainage:drainage123@localhost:5432/drainage_design"
    )

    # ── Redis ──
    redis_url: str = "redis://localhost:6379/0"

    # ── JWT Auth ──
    jwt_secret_key: str = "change-me-in-production-use-a-long-random-string"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440  # 24 hours

    # ── LLM / AI ──
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"
    embedding_api_url: str = "http://localhost:8080/embed"
    embedding_dim: int = 1024  # bge-large-zh-v1.5 dimension

    # ── MinIO ──
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin123"
    minio_bucket: str = "drainage-design"
    minio_secure: bool = False

    # ── RAG ──
    chunk_size: int = 1024
    chunk_overlap: int = 128
    retrieval_top_k: int = 8


@lru_cache()
def get_settings() -> Settings:
    return Settings()

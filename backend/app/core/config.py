"""Application settings, loaded from environment variables (see `.env.example`).

Model names, thresholds and secrets have no defaults on purpose: they must come
from configuration, never from code (CLAUDE.md sections 6 and 11).
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every runtime setting the backend reads."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Infrastructure
    database_url: str
    redis_url: str
    storage_backend: Literal["local", "s3"]
    storage_path: Path

    # API
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    cors_origins: list[str] = Field(default_factory=list)

    # Embeddings
    embedding_model: str
    embedding_device: str

    # LLM
    llm_provider: Literal["anthropic", "ollama"]
    llm_model: str
    llm_escalation_model: str
    anthropic_api_key: SecretStr = SecretStr("")
    ollama_base_url: str

    # Uploads and ingestion limits
    max_upload_mb: int = Field(gt=0)
    max_pages: int = Field(gt=0)
    max_docx_uncompressed_mb: int = Field(gt=0)
    ingestion_timeout_seconds: int = Field(gt=0)

    # OCR
    ocr_languages: str
    ocr_min_chars_per_page: int = Field(ge=0)
    ocr_dpi: int = Field(gt=0)
    ocr_timeout_seconds: int = Field(gt=0)

    # Chunking (max words keeps chunks inside the embedding model's input limit)
    chunk_window_sentences: int = Field(gt=0)
    chunk_stride_sentences: int = Field(gt=0)
    chunk_max_words: int = Field(gt=0)

    # External sources
    openalex_mailto: str = ""
    core_api_key: SecretStr = SecretStr("")
    semantic_scholar_api_key: SecretStr = SecretStr("")
    web_search_provider: str = "none"
    web_search_api_key: SecretStr = SecretStr("")

    # Detection thresholds
    shingle_size: int = Field(gt=0)
    minhash_permutations: int = Field(gt=0)
    exact_jaccard_threshold: float = Field(ge=0.0, le=1.0)
    semantic_candidate_threshold: float = Field(ge=0.0, le=1.0)
    semantic_top_k: int = Field(gt=0)
    min_match_words: int = Field(gt=0)

    # Auth
    jwt_secret: SecretStr = SecretStr("")
    jwt_expire_minutes: int = Field(default=480, gt=0)


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings, read once from the environment."""
    return Settings()  # values come from the environment

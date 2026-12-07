"""Application settings, loaded from environment variables (see `.env.example`).

Model names, thresholds and secrets have no defaults on purpose: they must come
from configuration, never from code (CLAUDE.md sections 6 and 11).
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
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
    # Hugging Face commit to pin; empty uses the newest one. Either way the exact revision used
    # is recorded in each analysis.
    embedding_revision: str = ""

    # LLM
    llm_provider: Literal["anthropic", "ollama"]
    llm_model: str
    llm_escalation_model: str
    anthropic_api_key: SecretStr = SecretStr("")
    ollama_base_url: str
    # Thinking effort for Claude (ignored by Ollama). Verification is a short classification task.
    llm_effort: Literal["low", "medium", "high"] = "low"
    explanation_language: Literal["en", "sw"] = "en"  # language of LLM explanations in reports

    # Uploads and ingestion limits
    max_upload_mb: int = Field(gt=0)
    max_pages: int = Field(gt=0)
    max_docx_uncompressed_mb: int = Field(gt=0)
    ingestion_timeout_seconds: int = Field(gt=0)
    analysis_timeout_seconds: int = Field(gt=0)

    # OCR
    ocr_languages: str
    ocr_min_chars_per_page: int = Field(ge=0)
    ocr_dpi: int = Field(gt=0)
    ocr_timeout_seconds: int = Field(gt=0)

    # Chunking (max words keeps chunks inside the embedding model's input limit)
    chunk_window_sentences: int = Field(gt=0)
    chunk_stride_sentences: int = Field(gt=0)
    chunk_max_words: int = Field(gt=0)

    # External sources (ADR 0006). Every source is optional: a missing key, an error or a rate
    # limit only skips that source, never the analysis.
    external_sources_enabled: bool = True
    openalex_mailto: str = ""
    openalex_api_key: SecretStr = SecretStr("")  # free; without it OpenAlex allows very little
    core_api_key: SecretStr = SecretStr("")  # without it CORE gives abstracts but no full text
    semantic_scholar_api_key: SecretStr = SecretStr("")
    web_search_provider: str = "none"
    web_search_api_key: SecretStr = SecretStr("")
    external_query_passages: int = Field(default=6, ge=0)  # passages turned into search queries
    external_results_per_query: int = Field(default=5, gt=0)
    external_max_records: int = Field(default=40, gt=0)  # works compared per analysis
    external_cache_days: int = Field(default=30, gt=0)
    external_timeout_seconds: float = Field(default=20.0, gt=0)

    # Comparison repository: "institution" compares a document only with its own institution's
    # repository; "all" uses every institution's (needs data-sharing agreements).
    repository_scope: Literal["institution", "all"] = "institution"

    # Detection thresholds (exact match: winnowed word shingles, ADR 0004)
    shingle_size: int = Field(gt=0)
    semantic_candidate_threshold: float = Field(ge=0.0, le=1.0)
    semantic_top_k: int = Field(gt=0)
    semantic_min_words: int = Field(gt=0)  # shorter sentences (headings, labels) are skipped
    min_match_words: int = Field(gt=0)

    # Auth
    jwt_secret: SecretStr = SecretStr("")
    jwt_expire_minutes: int = Field(default=480, gt=0)

    @model_validator(mode="after")
    def _match_words_cover_a_shingle(self) -> Self:
        if self.min_match_words < self.shingle_size:
            raise ValueError("MIN_MATCH_WORDS must be at least SHINGLE_SIZE")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings, read once from the environment."""
    return Settings()  # values come from the environment

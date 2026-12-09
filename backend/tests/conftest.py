"""Shared test fixtures. Unit tests never read the developer's real `.env`."""

from typing import Any

import pytest

from app.core.config import Settings

BASE_SETTINGS: dict[str, Any] = {
    "database_url": "postgresql+psycopg://mchambuzi:mchambuzi@localhost:5432/mchambuzi",
    "redis_url": "redis://localhost:6379/0",
    "storage_backend": "local",
    "storage_path": "/tmp/mchambuzi-test-uploads",
    "embedding_model": "test-embedding-model",
    "embedding_device": "cpu",
    "llm_provider": "anthropic",
    "llm_model": "test-llm",
    "llm_escalation_model": "test-llm-escalation",
    "ollama_base_url": "http://localhost:11434",
    "ocr_languages": "eng+swa",
    "ocr_min_chars_per_page": 50,
    "ocr_dpi": 150,
    "ocr_timeout_seconds": 60,
    "max_upload_mb": 5,
    "max_pages": 50,
    "max_docx_uncompressed_mb": 20,
    "ingestion_timeout_seconds": 600,
    "analysis_timeout_seconds": 600,
    "chunk_window_sentences": 3,
    "chunk_stride_sentences": 2,
    "chunk_max_words": 90,
    "shingle_size": 5,
    "semantic_candidate_threshold": 0.8,
    "semantic_top_k": 5,
    "semantic_min_words": 5,
    "min_match_words": 8,
}


def build_settings(**overrides: Any) -> Settings:
    """Build Settings from explicit values only (no environment, no .env file)."""
    return Settings(_env_file=None, **{**BASE_SETTINGS, **overrides})


@pytest.fixture
def settings() -> Settings:
    return build_settings()

"""Embedding models behind one interface. `get_embedder` loads the configured model once."""

from functools import lru_cache

from app.core.config import Settings
from app.embeddings.base import Embedder


def get_embedder(settings: Settings) -> Embedder:
    return _load(settings.embedding_model, settings.embedding_device, settings.embedding_revision)


@lru_cache(maxsize=1)
def _load(model_name: str, device: str, revision: str) -> Embedder:
    from app.embeddings.local import LocalEmbedder  # imports torch: only when really needed

    return LocalEmbedder(model_name, device, revision or None)


__all__ = ["Embedder", "get_embedder"]

"""Embedding models under test. Heavy imports happen only when a real model is loaded."""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from embedding_benchmark.metrics import FloatArray

# Weight formats we never need: sentence-transformers loads PyTorch weights.
_SKIP_FILES = ("onnx/*", "openvino/*", "*.onnx", "*.onnx_data", "*.h5", "*.msgpack", "*.ot")


@dataclass(frozen=True)
class ModelInfo:
    name: str  # Hugging Face id
    revision: str  # exact commit of the downloaded weights, for reproducibility
    dimension: int
    load_seconds: float


class Embedder(Protocol):
    @property
    def info(self) -> ModelInfo: ...

    def encode(self, texts: Sequence[str]) -> FloatArray: ...


class SentenceTransformerEmbedder:
    """Wraps a sentence-transformers model (works for BAAI/bge-m3 and LaBSE)."""

    def __init__(self, model_name: str, device: str, batch_size: int = 16) -> None:
        from huggingface_hub import list_repo_files, snapshot_download
        from sentence_transformers import SentenceTransformer

        started = time.perf_counter()
        skip = list(_SKIP_FILES)
        if any(f.endswith(".safetensors") for f in list_repo_files(model_name)):
            skip.append("pytorch_model.bin")  # same weights twice; keep the safer format
        local_path = Path(snapshot_download(model_name, ignore_patterns=skip))
        self._model = SentenceTransformer(str(local_path), device=device)
        self._batch_size = batch_size
        self._info = ModelInfo(
            name=model_name,
            revision=local_path.name,  # snapshot folders are named after the commit hash
            dimension=self._dimension(),
            load_seconds=time.perf_counter() - started,
        )

    @property
    def info(self) -> ModelInfo:
        return self._info

    def _dimension(self) -> int:
        # Renamed in newer sentence-transformers; support both.
        model = self._model
        getter = getattr(model, "get_embedding_dimension", None)
        return int((getter or model.get_sentence_embedding_dimension)() or 0)

    def encode(self, texts: Sequence[str]) -> FloatArray:
        vectors = self._model.encode(
            list(texts),
            batch_size=self._batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float64)

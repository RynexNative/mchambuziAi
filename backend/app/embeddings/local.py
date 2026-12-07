"""Embedding models that run on this machine with sentence-transformers (LaBSE, BGE-M3).

The model is resolved to an exact Hugging Face revision before loading. That revision is
recorded in every analysis, so a later model update can never change old results silently.
Torch is imported only here, and only when a model is first needed.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path, PurePath
from typing import Any

# Only what sentence-transformers loads: configs, tokenizer and PyTorch weights. Model repos also
# carry TensorFlow, ONNX and OpenVINO copies; LaBSE's full repo is over 5 GB instead of 1.9 GB.
MODEL_FILES = ["*.json", "*.txt", "*.model", "*.safetensors"]
LEGACY_WEIGHTS = "*.bin"  # only for repos without safetensors
OTHER_RUNTIMES = ["onnx/*", "openvino/*", "*.h5", "*.msgpack", "*.ot", "tf_*", "flax_*"]


def download(model_name: str, revision: str | None) -> str:
    """Download the model's PyTorch files (cached) and return the snapshot directory."""
    from huggingface_hub import snapshot_download

    path = snapshot_download(
        model_name, revision=revision, allow_patterns=MODEL_FILES, ignore_patterns=OTHER_RUNTIMES
    )
    if not any(Path(path).rglob("*.safetensors")):
        path = snapshot_download(
            model_name,
            revision=revision,
            allow_patterns=[*MODEL_FILES, LEGACY_WEIGHTS],
            ignore_patterns=OTHER_RUNTIMES,
        )
    return path


class LocalEmbedder:
    def __init__(
        self, model_name: str, device: str, revision: str | None = None, batch_size: int = 32
    ) -> None:
        from sentence_transformers import SentenceTransformer

        path = download(model_name, revision)
        self._model: Any = SentenceTransformer(path, device=device)
        self._name = model_name
        self._version = PurePath(path).name  # snapshots/<commit hash>
        self._batch_size = batch_size

    @property
    def model_name(self) -> str:
        return self._name

    @property
    def model_version(self) -> str:
        return self._version

    @property
    def dimension(self) -> int:
        # Renamed in sentence-transformers 5; keep working with both names.
        getter = (
            getattr(self._model, "get_embedding_dimension", None)
            or self._model.get_sentence_embedding_dimension
        )
        return int(getter())

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._model.encode(
            list(texts),
            batch_size=self._batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return [[float(x) for x in vector] for vector in vectors]

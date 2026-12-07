"""Embedding model interface (CLAUDE.md principle 6: providers are swappable by configuration).

Detection code only sees this protocol, so a local model, a cloud API or a test fake can be
used without changing it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class Embedder(Protocol):
    @property
    def model_name(self) -> str:
        """Stored with every vector; vectors of different models are never compared."""
        ...

    @property
    def model_version(self) -> str:
        """Exact revision (for example a Hugging Face commit), for the analysis snapshot."""
        ...

    @property
    def dimension(self) -> int: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """One unit-length vector per text, in order, so cosine similarity is a dot product."""
        ...

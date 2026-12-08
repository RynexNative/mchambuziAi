"""A deterministic stand-in for the embedding model, so unit tests never load torch.

Texts declared to share a meaning get vectors with cosine of about 0.95. Every other text gets
its own random unit vector, nearly orthogonal (cosine about 0) to all others. Identical texts
always get identical vectors.
"""

import hashlib
import json
import math
import random
from collections.abc import Callable, Sequence
from typing import Any

from app.llm.base import LLMError
from app.models.embedding import EMBEDDING_DIMENSION


class FakeEmbedder:
    model_name = "test-embedding-model"  # tests.conftest.BASE_SETTINGS["embedding_model"]
    model_version = "fake-revision-1"
    dimension = EMBEDDING_DIMENSION

    def __init__(
        self, same_meaning: Sequence[Sequence[str]] = (), model_name: str | None = None
    ) -> None:
        if model_name is not None:
            self.model_name = model_name
        self._concept = {
            text.strip(): f"concept-{i}" for i, group in enumerate(same_meaning) for text in group
        }
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        return [self._vector(text.strip()) for text in texts]

    def _vector(self, text: str) -> list[float]:
        concept = self._concept.get(text)
        if concept is None:
            return _unit(_random(text))
        base, noise = _random(concept), _random(text)
        return _unit([b + 0.3 * n for b, n in zip(base, noise, strict=True)])


def _random(key: str) -> list[float]:
    seed = int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "big")
    rng = random.Random(seed)
    return [rng.gauss(0.0, 1.0) for _ in range(EMBEDDING_DIMENSION)]


def _unit(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector]


class FakeLLM:
    """Answers with `respond(system, user)`; a dict is sent as JSON, a str as is.

    `fail=True` behaves like an unreachable provider. Every call is recorded.
    """

    provider = "fake"
    model = "fake-llm-1"

    def __init__(
        self,
        respond: Callable[[str, str], dict[str, Any] | str] | None = None,
        *,
        fail: bool = False,
        provider: str = "fake",
        model: str = "fake-llm-1",
    ) -> None:
        self.provider = provider
        self.model = model
        self._respond = respond or (lambda _s, _u: {})
        self._fail = fail
        self.calls: list[tuple[str, str]] = []

    def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> str:
        self.calls.append((system, user))
        if self._fail:
            raise LLMError("fake provider is down")
        answer = self._respond(system, user)
        return answer if isinstance(answer, str) else json.dumps(answer)

    def calls_for(self, prompt: str) -> list[tuple[str, str]]:
        """Calls of one prompt: "verify", "queries" or "summary"."""
        marker = PROMPT_MARKERS[prompt]
        return [(s, u) for s, u in self.calls if marker in s]


# A phrase only that prompt's system message contains.
PROMPT_MARKERS = {
    "verify": "You decide what kind of similarity it is",
    "queries": "write search queries",
    "summary": "Write a short overview",
}

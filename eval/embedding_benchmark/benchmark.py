"""Run one embedding model over the sentence pairs and collect its results."""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from embedding_benchmark.embedders import Embedder, ModelInfo
from embedding_benchmark.metrics import (
    FloatArray,
    PairMetrics,
    compute_metrics,
    similarity_matrix,
    top1_predictions,
)
from embedding_benchmark.pairs import SentencePair


@dataclass(frozen=True)
class Miss:
    """An English sentence whose closest Kiswahili sentence was not its translation."""

    pair_id: str
    predicted_pair_id: str
    same_group: bool  # confused with a near-identical sentence from its own hard group
    english: str
    predicted_kiswahili: str


@dataclass(frozen=True)
class ModelResult:
    model: ModelInfo
    encode_seconds: float
    metrics: PairMetrics
    recall_at_1_by_domain: dict[str, float]  # English -> Kiswahili
    recall_at_1_by_difficulty: dict[str, float]  # English -> Kiswahili
    misses: tuple[Miss, ...]  # English -> Kiswahili


def evaluate_model(embedder: Embedder, pairs: tuple[SentencePair, ...]) -> ModelResult:
    started = time.perf_counter()
    english = embedder.encode([p.english for p in pairs])
    kiswahili = embedder.encode([p.kiswahili for p in pairs])
    encode_seconds = time.perf_counter() - started
    return ModelResult(
        model=embedder.info,
        encode_seconds=encode_seconds,
        metrics=compute_metrics(english, kiswahili),
        recall_at_1_by_domain=recall_by(english, kiswahili, pairs, key=lambda p: p.domain),
        recall_at_1_by_difficulty=recall_by(english, kiswahili, pairs, key=lambda p: p.difficulty),
        misses=find_misses(english, kiswahili, pairs),
    )


def recall_by(
    english: FloatArray,
    kiswahili: FloatArray,
    pairs: tuple[SentencePair, ...],
    key: Callable[[SentencePair], str],
) -> dict[str, float]:
    """Recall@1 per category. Retrieval still searches all pairs, not only the category."""
    hits = top1_predictions(similarity_matrix(english, kiswahili)) == np.arange(len(pairs))
    by_key: dict[str, list[bool]] = defaultdict(list)
    for pair, hit in zip(pairs, hits, strict=True):
        by_key[key(pair)].append(bool(hit))
    return {name: sum(h) / len(h) for name, h in sorted(by_key.items())}


def find_misses(
    english: FloatArray, kiswahili: FloatArray, pairs: tuple[SentencePair, ...]
) -> tuple[Miss, ...]:
    predicted = top1_predictions(similarity_matrix(english, kiswahili))
    return tuple(
        Miss(
            pair_id=pair.pair_id,
            predicted_pair_id=pairs[guess].pair_id,
            same_group=bool(pair.group) and pair.group == pairs[guess].group,
            english=pair.english,
            predicted_kiswahili=pairs[guess].kiswahili,
        )
        for i, (pair, guess) in enumerate(zip(pairs, predicted, strict=True))
        if guess != i
    )

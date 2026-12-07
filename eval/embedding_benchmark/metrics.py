"""Retrieval metrics for aligned sentence pairs. Pure numpy, no model code.

Row i of the English matrix and row i of the Kiswahili matrix are translations of each other.
Every other combination is a negative (different meaning, sometimes the same topic).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]

REPORT_THRESHOLDS = (0.5, 0.6, 0.7, 0.8, 0.9)


@dataclass(frozen=True)
class DirectionScores:
    recall_at_1: float  # share of queries whose true translation ranks first
    recall_at_5: float
    mrr: float  # mean reciprocal rank


@dataclass(frozen=True)
class Distribution:
    mean: float
    minimum: float
    p5: float
    p50: float
    p95: float
    maximum: float


@dataclass(frozen=True)
class ThresholdRates:
    threshold: float
    true_positive_rate: float  # translations scoring >= threshold
    false_positive_rate: float  # non-translations scoring >= threshold


@dataclass(frozen=True)
class PairMetrics:
    en_to_sw: DirectionScores
    sw_to_en: DirectionScores
    positives: Distribution  # cosine of true translation pairs
    hardest_negatives: Distribution  # per English sentence, its closest wrong Kiswahili sentence
    best_threshold: ThresholdRates  # maximises TPR - FPR (Youden's J)
    at_thresholds: tuple[ThresholdRates, ...]


def similarity_matrix(english: ArrayLike, kiswahili: ArrayLike) -> FloatArray:
    """Cosine similarity of every English row with every Kiswahili row."""
    en = _normalize_rows(np.asarray(english, dtype=np.float64))
    sw = _normalize_rows(np.asarray(kiswahili, dtype=np.float64))
    if en.shape != sw.shape:
        raise ValueError(f"shape mismatch: {en.shape} vs {sw.shape}")
    return en @ sw.T


def true_pair_ranks(sim: FloatArray) -> IntArray:
    """1-based rank of the true pair (the diagonal) within each row. Ties count against us."""
    diagonal = np.diag(sim)
    # `>=` counts the true pair itself plus every wrong pair that scores at least as high.
    return np.asarray((sim >= diagonal[:, None]).sum(axis=1), dtype=np.int64)


def direction_scores(sim: FloatArray) -> DirectionScores:
    ranks = true_pair_ranks(sim)
    return DirectionScores(
        recall_at_1=float(np.mean(ranks <= 1)),
        recall_at_5=float(np.mean(ranks <= 5)),
        mrr=float(np.mean(1.0 / ranks)),
    )


def top1_predictions(sim: FloatArray) -> IntArray:
    """Index of the best-scoring column for each row."""
    return np.asarray(np.argmax(sim, axis=1), dtype=np.int64)


def positive_scores(sim: FloatArray) -> FloatArray:
    return np.asarray(np.diag(sim), dtype=np.float64)


def negative_scores(sim: FloatArray) -> FloatArray:
    return np.asarray(sim[~np.eye(sim.shape[0], dtype=bool)], dtype=np.float64)


def hardest_negative_scores(sim: FloatArray) -> FloatArray:
    masked = sim.copy()
    np.fill_diagonal(masked, -np.inf)
    return np.asarray(masked.max(axis=1), dtype=np.float64)


def distribution(values: FloatArray) -> Distribution:
    p5, p50, p95 = np.percentile(values, [5, 50, 95])
    return Distribution(
        mean=float(np.mean(values)),
        minimum=float(np.min(values)),
        p5=float(p5),
        p50=float(p50),
        p95=float(p95),
        maximum=float(np.max(values)),
    )


def rates_at(positives: FloatArray, negatives: FloatArray, threshold: float) -> ThresholdRates:
    return ThresholdRates(
        threshold=threshold,
        true_positive_rate=float(np.mean(positives >= threshold)),
        false_positive_rate=float(np.mean(negatives >= threshold)),
    )


def best_threshold(positives: FloatArray, negatives: FloatArray) -> ThresholdRates:
    """Threshold that best separates translations from non-translations (max TPR - FPR)."""
    candidates = np.unique(np.concatenate([positives, negatives]))
    tpr = 1.0 - np.searchsorted(np.sort(positives), candidates, side="left") / positives.size
    fpr = 1.0 - np.searchsorted(np.sort(negatives), candidates, side="left") / negatives.size
    best = int(np.argmax(tpr - fpr))
    return ThresholdRates(
        threshold=float(candidates[best]),
        true_positive_rate=float(tpr[best]),
        false_positive_rate=float(fpr[best]),
    )


def compute_metrics(english: ArrayLike, kiswahili: ArrayLike) -> PairMetrics:
    sim = similarity_matrix(english, kiswahili)
    if sim.shape[0] < 2:
        raise ValueError("need at least two pairs")
    pos, neg = positive_scores(sim), negative_scores(sim)
    return PairMetrics(
        en_to_sw=direction_scores(sim),
        sw_to_en=direction_scores(sim.T),
        positives=distribution(pos),
        hardest_negatives=distribution(hardest_negative_scores(sim)),
        best_threshold=best_threshold(pos, neg),
        at_thresholds=tuple(rates_at(pos, neg, t) for t in REPORT_THRESHOLDS),
    )


def _normalize_rows(matrix: FloatArray) -> FloatArray:
    if matrix.ndim != 2 or matrix.shape[0] == 0:
        raise ValueError("expected a non-empty 2-D matrix")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise ValueError("embedding with zero length")
    return matrix / norms

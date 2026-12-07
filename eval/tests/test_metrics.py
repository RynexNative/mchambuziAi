import numpy as np
import pytest

from embedding_benchmark.metrics import (
    best_threshold,
    compute_metrics,
    rates_at,
    similarity_matrix,
    true_pair_ranks,
)


def test_identical_embeddings_give_perfect_scores():
    vectors = np.eye(4)
    metrics = compute_metrics(vectors, vectors)
    assert metrics.en_to_sw.recall_at_1 == 1.0
    assert metrics.sw_to_en.mrr == 1.0
    assert metrics.positives.mean == pytest.approx(1.0)
    assert metrics.best_threshold.true_positive_rate == 1.0
    assert metrics.best_threshold.false_positive_rate == 0.0


def test_swapped_rows_lower_recall():
    english = np.eye(4)
    kiswahili = np.eye(4)
    kiswahili[[0, 1]] = [[0.3, 1, 0, 0], [1, 0.3, 0, 0]]  # p0 and p1 each prefer the other
    metrics = compute_metrics(english, kiswahili)
    assert metrics.en_to_sw.recall_at_1 == 0.5
    assert metrics.en_to_sw.recall_at_5 == 1.0
    assert metrics.en_to_sw.mrr == pytest.approx((0.5 + 0.5 + 1 + 1) / 4)


def test_similarity_is_cosine_regardless_of_length():
    sim = similarity_matrix([[3.0, 0.0], [0.0, 1.0]], [[1.0, 0.0], [0.0, 5.0]])
    assert sim == pytest.approx(np.eye(2))


def test_ties_count_against_the_true_pair():
    sim = np.array([[0.5, 0.5], [0.1, 0.9]])
    assert list(true_pair_ranks(sim)) == [2, 1]


def test_best_threshold_separates_scores():
    positives = np.array([0.80, 0.85, 0.90])
    negatives = np.array([0.20, 0.40, 0.70])
    choice = best_threshold(positives, negatives)
    assert 0.70 < choice.threshold <= 0.80
    assert (choice.true_positive_rate, choice.false_positive_rate) == (1.0, 0.0)


def test_rates_at_threshold():
    rates = rates_at(np.array([0.6, 0.9]), np.array([0.1, 0.65, 0.95, 0.2]), 0.7)
    assert rates.true_positive_rate == 0.5
    assert rates.false_positive_rate == 0.25


def test_shape_mismatch_is_rejected():
    with pytest.raises(ValueError, match="shape"):
        similarity_matrix(np.eye(3), np.eye(2, 3))


def test_zero_vector_is_rejected():
    with pytest.raises(ValueError, match="zero"):
        similarity_matrix(np.zeros((2, 2)), np.eye(2))

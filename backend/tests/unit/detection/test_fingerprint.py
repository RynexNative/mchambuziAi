import random

import pytest

from app.detection.fingerprint import (
    FingerprintConfig,
    compare,
    fingerprints,
    shingle_hashes,
    tokenize,
    winnow,
)

CONFIG = FingerprintConfig(shingle_size=5, min_match_words=8)
COPIED_SW = (
    "Wakulima wadogo wa mahindi katika wilaya ya Kongwa walipata mavuno hafifu kwa sababu ya "
    "ukame wa muda mrefu."
)
OWN_SW = "Utafiti huu ulitumia hojaji na mahojiano ya ana kwa ana na viongozi wa vijiji."
OWN_EN = "Data were collected through questionnaires and interviews with village leaders."


def test_config_derives_window_and_scheme() -> None:
    assert CONFIG.window == 4
    assert CONFIG.scheme == "k5-m8-v1"
    with pytest.raises(ValueError, match="shingle_size"):
        FingerprintConfig(shingle_size=9, min_match_words=8)


def test_tokenize_casefolds_drops_punctuation_and_keeps_offsets() -> None:
    text = "Ng'ombe, MBUZI; na kuku (2019)."
    tokens = tokenize(text)
    assert [t.word for t in tokens] == ["ng", "ombe", "mbuzi", "na", "kuku", "2019"]
    assert all(text[t.start : t.end].casefold() == t.word for t in tokens)


def test_hashes_are_stable_signed_64_bit() -> None:
    hashes = shingle_hashes(tokenize(COPIED_SW), 5)
    assert hashes == shingle_hashes(tokenize(COPIED_SW.upper()), 5)
    assert len(hashes) == len(tokenize(COPIED_SW)) - 4
    assert all(-(2**63) <= h < 2**63 for h in hashes)
    assert shingle_hashes(tokenize("maneno manne tu hapa"), 5) == []


def test_winnow_keeps_window_minimums() -> None:
    assert winnow([5, 3, 9, 1, 7], 2) == {3, 1}
    assert winnow([4, 2], 4) == {2}
    assert winnow([], 4) == set()


def test_any_shared_run_of_min_words_shares_a_fingerprint() -> None:
    """The winnowing guarantee, checked on random contexts around a random 8-word passage."""
    rng = random.Random(7)
    vocabulary = (OWN_SW + " " + OWN_EN + " " + COPIED_SW).split()
    for _ in range(300):
        passage = " ".join(rng.choices(vocabulary, k=CONFIG.min_match_words))
        left = " ".join(rng.choices(vocabulary, k=rng.randrange(0, 30)))
        right = " ".join(rng.choices(vocabulary, k=rng.randrange(0, 30)))
        other = " ".join(rng.choices(vocabulary, k=rng.randrange(0, 30)))
        assert fingerprints(f"{left} {passage} {right}", CONFIG) & fingerprints(
            f"{other} {passage}", CONFIG
        )


def test_compare_finds_a_copied_sentence_inside_own_text() -> None:
    suspect = f"{OWN_SW} {COPIED_SW} {OWN_EN}"
    source = f"Sura ya pili. {COPIED_SW.upper()} Hitimisho."
    result = compare(suspect, source, CONFIG)
    assert result is not None
    copied_words = len(tokenize(COPIED_SW))
    assert result.matched_words == copied_words
    assert result.longest_run_words == copied_words
    assert result.total_words == len(tokenize(suspect))
    assert suspect[result.start : result.end] == COPIED_SW.rstrip(".")
    assert result.coverage == pytest.approx(copied_words / len(tokenize(suspect)))


def test_compare_ignores_runs_shorter_than_min_words() -> None:
    seven = " ".join(COPIED_SW.split()[:7])
    assert compare(f"{OWN_SW} {seven}", f"{seven} {OWN_EN}", CONFIG) is None
    assert compare(OWN_SW, OWN_EN, CONFIG) is None


def test_compare_survives_small_edits_between_long_runs() -> None:
    words = COPIED_SW.split()
    words[8] = "hasa"  # one changed word in the middle; both halves are 8+ words
    result = compare(" ".join(words), COPIED_SW, CONFIG)
    assert result is not None
    assert result.matched_words < len(tokenize(COPIED_SW))
    assert result.longest_run_words >= CONFIG.min_match_words

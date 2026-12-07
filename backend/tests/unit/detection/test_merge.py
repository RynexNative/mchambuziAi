import uuid

from app.detection.merge import Candidate, merge_candidates
from app.domain.enums import MatchType

SOURCE = "Sentensi ya kwanza. Sentensi ya pili.\n\nSentensi ya tatu. Mbali sana na hizo."
SUSPECT = "Yangu. Sentensi ya kwanza. Sentensi ya pili. Sentensi ya tatu. Yangu tena."
C1, C2 = uuid.uuid4(), uuid.uuid4()


def span(text: str, part: str) -> tuple[int, int]:
    start = text.index(part)
    return start, start + len(part)


def candidate(part: str, source_part: str, chunk=C1, kind=MatchType.EXACT, sim=0.5, src="a"):
    start, end = span(SUSPECT, part)
    source_start, source_end = span(SOURCE, source_part)
    return Candidate(chunk, start, end, src, source_start, source_end, kind, sim)


def test_overlapping_and_touching_matches_become_one_passage() -> None:
    first = candidate(
        "Sentensi ya kwanza. Sentensi ya pili.", "Sentensi ya kwanza. Sentensi ya pili."
    )
    second = candidate(
        "Sentensi ya pili. Sentensi ya tatu.",
        "Sentensi ya pili.\n\nSentensi ya tatu.",
        chunk=C2,
        sim=0.9,
    )
    [passage] = merge_candidates([second, first], SUSPECT, {"a": SOURCE})
    assert SUSPECT[passage.start : passage.end] == (
        "Sentensi ya kwanza. Sentensi ya pili. Sentensi ya tatu."
    )
    assert SOURCE[passage.source_start : passage.source_end] == (
        "Sentensi ya kwanza. Sentensi ya pili.\n\nSentensi ya tatu."
    )
    assert passage.chunk_id == C1
    assert passage.similarity == 0.9


def test_whitespace_gap_merges_but_text_gap_does_not() -> None:
    a = candidate("Sentensi ya kwanza.", "Sentensi ya kwanza.")
    b = candidate("Sentensi ya pili.", "Sentensi ya pili.")
    assert len(merge_candidates([a, b], SUSPECT, {"a": SOURCE})) == 1
    # Adjacent in the submission, but far apart in the source: two passages.
    far = candidate("Sentensi ya tatu.", "Mbali sana na hizo.")
    first = candidate("Sentensi ya kwanza.", "Sentensi ya kwanza.")
    assert len(merge_candidates([first, far], SUSPECT, {"a": SOURCE})) == 2


def test_sources_and_match_types_stay_apart() -> None:
    exact = candidate("Sentensi ya kwanza.", "Sentensi ya kwanza.")
    paraphrase = candidate("Sentensi ya pili.", "Sentensi ya pili.", kind=MatchType.PARAPHRASE)
    other = candidate("Sentensi ya pili.", "Sentensi ya pili.", src="b")
    passages = merge_candidates([other, paraphrase, exact], SUSPECT, {"a": SOURCE, "b": SOURCE})
    assert [(p.source_id, p.match_type) for p in passages] == [
        ("a", MatchType.EXACT),
        ("a", MatchType.PARAPHRASE),
        ("b", MatchType.EXACT),
    ]
    assert merge_candidates([], SUSPECT, {}) == []

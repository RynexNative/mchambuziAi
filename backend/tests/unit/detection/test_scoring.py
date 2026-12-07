from app.detection.scoring import (
    ScoredMatch,
    counts_toward_score,
    merge_intervals,
    score,
    word_starts,
    words_in,
)
from app.domain.enums import MatchType, SourceType, Verdict

# 10 counted words, then a reference list that must not count.
BODY = "Walimu wa shule za vijijini waliripoti uhaba mkubwa wa vifaa."
REFERENCES = " Marejeo: Mushi (2019) Elimu Tanzania."
TEXT = BODY + REFERENCES
COUNTED = [(0, len(BODY))]


def span(phrase: str) -> tuple[int, int]:
    start = TEXT.index(phrase)
    return start, start + len(phrase)


def match(
    phrase: str,
    ref: str = "doc-a",
    match_type: MatchType = MatchType.EXACT,
    source_type: SourceType = SourceType.REPOSITORY,
    title: str | None = "Tasnifu A",
) -> ScoredMatch:
    start, end = span(phrase)
    return ScoredMatch(start, end, source_type, ref, title, match_type)


def test_merge_intervals_joins_overlapping_and_touching_spans() -> None:
    assert merge_intervals([(5, 9), (0, 3), (3, 4), (8, 12), (20, 20)]) == [(0, 4), (5, 12)]


def test_words_in_counts_words_that_start_inside_a_span() -> None:
    starts = word_starts("aa bb cc dd")  # 0, 3, 6, 9
    assert words_in(starts, [(2, 7)]) == [1, 2]
    assert words_in(starts, []) == []


def test_only_counted_text_is_scored() -> None:
    result = score(TEXT, COUNTED, [match("Walimu wa shule za vijijini")])
    assert result.total_words == 10  # the reference list is not counted
    assert result.matched_words == 5
    assert result.similarity_percent == 50.0


def test_matches_inside_excluded_text_add_nothing() -> None:
    result = score(TEXT, COUNTED, [match("Mushi (2019) Elimu Tanzania.")])
    assert result.matched_words == 0
    assert result.by_source[0].matched_words == 0


def test_overlapping_sources_count_each_word_once_in_the_total() -> None:
    a = match("Walimu wa shule za vijijini", ref="doc-a")
    b = match("za vijijini waliripoti uhaba", ref="10.1/b", source_type=SourceType.CROSSREF)
    result = score(TEXT, COUNTED, [a, b])
    assert result.matched_words == 7
    assert [(s.source_ref, s.matched_words) for s in result.by_source] == [
        ("doc-a", 5),
        ("10.1/b", 4),
    ]
    assert sum(s.percent for s in result.by_source) > result.similarity_percent


def test_type_breakdown_adds_up_to_the_total_with_exact_first() -> None:
    exact = match("Walimu wa shule za vijijini", match_type=MatchType.EXACT)
    translated = match("za vijijini waliripoti uhaba", match_type=MatchType.TRANSLATION)
    result = score(TEXT, COUNTED, [exact, translated])
    assert result.by_type == {
        MatchType.EXACT: 50.0,
        MatchType.TRANSLATION: 20.0,
        MatchType.PARAPHRASE: 0.0,
    }
    assert sum(result.by_type.values()) == result.similarity_percent


def test_empty_document_scores_zero_without_dividing_by_zero() -> None:
    result = score("", [], [])
    assert (result.total_words, result.similarity_percent, result.by_source) == (0, 0.0, [])


def test_only_plagiarism_and_unverified_matches_count_unless_excluded() -> None:
    assert counts_toward_score(Verdict.PLAGIARISM, excluded_by_user=False)
    assert counts_toward_score(Verdict.UNVERIFIED, excluded_by_user=False)
    assert not counts_toward_score(Verdict.PLAGIARISM, excluded_by_user=True)
    for verdict in (Verdict.PROPERLY_CITED, Verdict.COMMON_ACADEMIC_PHRASE, Verdict.FALSE_MATCH):
        assert not counts_toward_score(verdict, excluded_by_user=False)

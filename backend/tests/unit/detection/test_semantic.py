import uuid

from app.detection.semantic import (
    Neighbour,
    SemanticUnit,
    match_type,
    semantic_candidates,
    semantic_units,
)
from app.domain.enums import Language, MatchType
from tests.unit.fakes import FakeEmbedder

SW = "Wakulima wengi wa mpunga walipata hasara kubwa kutokana na mafuriko ya mwaka jana."
EN = "Most rice farmers suffered heavy losses because of last year's floods."
TEXT = f"SURA YA PILI\n\n{SW} {EN} Jedwali 4.2.\n\nMatokeo yalionyesha kuwa elimu ni muhimu sana."
C1, C2 = uuid.uuid4(), uuid.uuid4()


def test_units_are_counted_sentences_once_each_in_order() -> None:
    second_paragraph = TEXT.index("Matokeo")
    chunks = [(C2, TEXT.index(EN), len(TEXT)), (C1, TEXT.index(SW), second_paragraph - 2)]
    units = semantic_units(TEXT, chunks, max_words=90, min_words=5, default_language=Language.SW)
    assert [u.text for u in units] == [
        SW,
        EN,
        "Matokeo yalionyesha kuwa elimu ni muhimu sana.",
    ]
    assert [u.chunk_id for u in units] == [C1, C1, C2]  # first chunk containing the sentence
    assert [u.language for u in units] == [Language.SW, Language.EN, Language.SW]
    assert all(TEXT[u.start : u.end] == u.text for u in units)  # "Jedwali 4.2." is too short


def test_long_sentences_are_split_to_fit_the_model() -> None:
    long = " ".join(["neno"] * 25) + "."
    [first, second] = semantic_units(
        long, [(C1, 0, len(long))], max_words=20, min_words=5, default_language=Language.SW
    )
    assert len(first.text.split()) == 20
    assert len(second.text.split()) == 5


def test_match_type_follows_languages() -> None:
    assert match_type(Language.SW, Language.EN) is MatchType.TRANSLATION
    assert match_type(Language.EN, Language.SW) is MatchType.TRANSLATION
    assert match_type(Language.SW, Language.SW) is MatchType.PARAPHRASE
    assert match_type(Language.MIXED, Language.EN) is MatchType.PARAPHRASE


def test_candidates_keep_best_per_source_and_skip_exact_overlaps() -> None:
    unit = SemanticUnit(C1, 10, 60, SW, Language.SW)
    doc_a, doc_b, doc_c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    found = [
        Neighbour(doc_a, 0, 40, Language.EN, 0.81),
        Neighbour(doc_a, 50, 90, Language.EN, 0.92),
        Neighbour(doc_b, 0, 40, Language.SW, 0.95),  # already an exact match: skipped
        Neighbour(doc_c, 0, 40, Language.SW, 0.69),  # below the threshold
    ]
    candidates = semantic_candidates([unit], [found], 0.70, {str(doc_b): [(30, 80)]})
    [candidate] = candidates
    assert candidate.source_id == str(doc_a)
    assert (candidate.source_start, candidate.source_end) == (50, 90)
    assert candidate.match_type is MatchType.TRANSLATION
    assert candidate.similarity == 0.92
    assert (candidate.start, candidate.end, candidate.chunk_id) == (10, 60, C1)


def test_fake_embedder_models_meaning() -> None:
    fake = FakeEmbedder([[SW, EN]])
    sw, en, other, again = fake.embed([SW, EN, "Maji ni uhai kwa viumbe vyote.", SW])

    def cosine(a, b):
        return sum(x * y for x, y in zip(a, b, strict=True))

    assert cosine(sw, en) > 0.85
    assert abs(cosine(sw, other)) < 0.2
    assert cosine(sw, again) > 0.999

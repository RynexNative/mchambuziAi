import uuid

from app.detection.exact import (
    SourceChunk,
    SuspectChunk,
    candidates_by_chunk,
    find_exact_matches,
)
from app.detection.fingerprint import FingerprintConfig, fingerprints

CONFIG = FingerprintConfig(shingle_size=5, min_match_words=8)
COPIED = (
    "Matokeo yanaonyesha kuwa asilimia sitini ya wakulima hawakupata mikopo kutoka benki "
    "za biashara."
)
OTHER = "The study area has two rainy seasons and most households keep goats and chickens."


def test_candidates_come_from_shared_fingerprints() -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    s1, s2 = uuid.uuid4(), uuid.uuid4()
    candidates = candidates_by_chunk({a: {1, 2}, b: {9}}, [(1, s1), (2, s2), (2, s1), (5, s2)])
    assert candidates == {a: {s1, s2}}


def test_keeps_the_best_source_chunk_per_document() -> None:
    suspect = SuspectChunk(uuid.uuid4(), f"Kwa mujibu wa utafiti huu, {COPIED} {OTHER}")
    document, other_document = uuid.uuid4(), uuid.uuid4()
    half = " ".join(COPIED.split()[:9])
    sources = {
        chunk.id: chunk
        for chunk in (
            SourceChunk(uuid.uuid4(), document, f"{half} mwisho."),
            SourceChunk(uuid.uuid4(), document, f"Utangulizi. {COPIED}"),
            SourceChunk(uuid.uuid4(), other_document, f"{COPIED} {OTHER}"),
            SourceChunk(uuid.uuid4(), other_document, "Hakuna kinachofanana hapa kabisa leo."),
        )
    }
    candidates = {suspect.id: set(sources) | {uuid.uuid4()}}  # an unknown id is skipped
    matches = find_exact_matches([suspect], sources, candidates, CONFIG)

    by_document = {m.source_document_id: m for m in matches}
    assert set(by_document) == {document, other_document}
    assert sources[by_document[document].source_chunk_id].text == f"Utangulizi. {COPIED}"
    assert by_document[other_document].matched_words > by_document[document].matched_words
    assert all(0 < m.similarity <= 1 for m in matches)


def test_index_and_lookup_round_trip() -> None:
    """What the worker does: index sources, look up the suspect's fingerprints, verify."""
    source = SourceChunk(uuid.uuid4(), uuid.uuid4(), f"{OTHER} {COPIED}")
    clean = SourceChunk(uuid.uuid4(), uuid.uuid4(), "Maji ni uhai na kila kiumbe kinayahitaji.")
    index = [(v, c.id) for c in (source, clean) for v in fingerprints(c.text, CONFIG)]
    suspect = SuspectChunk(uuid.uuid4(), COPIED)
    candidates = candidates_by_chunk({suspect.id: fingerprints(suspect.text, CONFIG)}, index)
    assert candidates == {suspect.id: {source.id}}
    sources = {source.id: source, clean.id: clean}
    [match] = find_exact_matches([suspect], sources, candidates, CONFIG)
    assert match.similarity == 1.0


def test_spans_are_document_offsets_on_both_sides() -> None:
    suspect_doc = f"Utangulizi wangu. {COPIED} {OTHER}"
    source_doc = f"{OTHER}\n\nSura ya pili. {COPIED}"
    suspect_start = suspect_doc.index("Utangulizi")
    source_start = source_doc.index("Sura")
    suspect = SuspectChunk(uuid.uuid4(), suspect_doc[suspect_start:], start=suspect_start)
    source = SourceChunk(uuid.uuid4(), uuid.uuid4(), source_doc[source_start:], start=source_start)
    [match] = find_exact_matches([suspect], {source.id: source}, {suspect.id: {source.id}}, CONFIG)
    assert suspect_doc[match.start : match.end] == COPIED.rstrip(".")
    assert source_doc[match.source_start : match.source_end] == COPIED.rstrip(".")

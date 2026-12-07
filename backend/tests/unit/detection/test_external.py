import uuid

from app.detection.exact import SuspectChunk
from app.detection.external import exact_against_records, nearest_units, record_id, record_units
from app.detection.fingerprint import FingerprintConfig
from app.domain.enums import Language, SourceType
from app.sources.base import SourceRecord

EN = "Teachers in rural schools reported a severe shortage of teaching and learning materials."
SW = "Walimu wa shule za vijijini waliripoti uhaba mkubwa wa vifaa vya kufundishia."
WORK = SourceRecord(SourceType.CROSSREF, "10.9/x", "T", None, f"{EN} Short one. {SW}")


def test_record_ids_are_stable_per_source_and_reference() -> None:
    assert record_id(WORK) == record_id(SourceRecord(SourceType.CROSSREF, "10.9/x", None, None, ""))
    assert record_id(WORK) != record_id(SourceRecord(SourceType.CORE, "10.9/x", None, None, ""))


def test_record_units_skip_short_sentences_and_respect_the_cap() -> None:
    units = record_units([WORK], min_words=5, max_words=90, max_per_record=10)
    assert [u.text for u in units] == [EN, SW]
    assert [u.language for u in units] == [Language.EN, Language.SW]
    assert all(WORK.text[u.start : u.end] == u.text for u in units)
    assert len(record_units([WORK], min_words=5, max_words=90, max_per_record=1)) == 1


def test_nearest_units_ranks_by_cosine() -> None:
    units = record_units([WORK], min_words=5, max_words=90, max_per_record=10)
    [found] = nearest_units([[0.0, 1.0]], units, [[1.0, 0.0], [0.6, 0.8]], top_k=1)
    [best] = found
    assert (best.start, best.end) == (units[1].start, units[1].end)
    assert abs(best.similarity - 0.8) < 1e-6
    assert nearest_units([[1.0, 0.0]], [], [], top_k=3) == [[]]


def test_exact_copies_from_a_work_have_offsets_on_both_sides() -> None:
    suspect_text = f"Sura hii inaeleza mbinu za utafiti. {EN}"
    chunk = SuspectChunk(uuid.uuid4(), suspect_text, start=100)
    [match] = exact_against_records([chunk], [WORK], FingerprintConfig(5, 8))
    assert match.source_document_id == record_id(WORK)
    assert WORK.text[match.source_start : match.source_end] == EN.rstrip(".")
    assert suspect_text[match.start - 100 : match.end - 100] == EN.rstrip(".")

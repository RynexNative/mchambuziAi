import itertools

import pytest

from app.domain.enums import SectionKind
from app.ingestion.extract import assemble
from app.ingestion.structure import (
    FRONT_MATTER,
    QUOTED_AND_CITED,
    find_cited_quotes,
    find_sections,
    heading_kind,
)
from app.ingestion.types import SectionSpan, Span
from tests.unit.ingestion.builders import PROSE_SW, thesis_paragraphs


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("REFERENCES", SectionKind.REFERENCES),
        ("Marejeleo", SectionKind.REFERENCES),
        ("Table of Contents", SectionKind.TOC),
        ("IKISIRI", SectionKind.ABSTRACT),
        ("CHAPTER ONE", SectionKind.BODY),
        ("SURA YA PILI", SectionKind.BODY),
        ("Sura ya Kumi na Moja", SectionKind.BODY),
        ("CHAPTER 3: METHODOLOGY", SectionKind.BODY),
        ("Chapter IV", SectionKind.BODY),
        ("1. Introduction", SectionKind.BODY),
        ("Appendix B: Questionnaire", SectionKind.APPENDIX),
        ("Shukrani", FRONT_MATTER),
        ("Marejeleo ........ 40", None),  # a TOC line, not a heading
        (PROSE_SW, None),
    ],
)
def test_heading_kind(text: str, expected: object) -> None:
    assert heading_kind(text) == expected


def sections_by_kind() -> tuple[str, list[SectionSpan]]:
    extracted = assemble(thesis_paragraphs(), page_count=6)
    return extracted.text, find_sections(extracted)


def test_sections_cover_the_whole_text_without_gaps() -> None:
    text, sections = sections_by_kind()
    assert sections[0].span.start == 0
    assert sections[-1].span.end == len(text)
    for previous, current in itertools.pairwise(sections):
        assert previous.span.end == current.span.start


def test_thesis_structure_and_exclusions() -> None:
    text, sections = sections_by_kind()
    found = [
        (s.kind, s.excluded, text[s.span.start : s.span.end].split("\n\n")[0]) for s in sections
    ]
    assert found == [
        (SectionKind.TITLE_PAGE, True, "CHUO KIKUU CHA MFANO"),
        (SectionKind.TOC, True, "YALIYOMO"),
        (SectionKind.ABSTRACT, False, "IKISIRI"),
        (SectionKind.BODY, False, "SURA YA KWANZA"),
        (SectionKind.REFERENCES, True, "MAREJELEO"),
        (SectionKind.APPENDIX, False, "KIAMBATISHO A"),
    ]


def test_summary_heading_inside_a_chapter_stays_body() -> None:
    paragraphs = [
        ("CHAPTER ONE", None, False),
        (PROSE_SW, None, False),
        ("Abstract", None, False),  # after the body started, front-matter headings are ignored
        (PROSE_SW, None, False),
    ]
    sections = find_sections(assemble(paragraphs, page_count=None))
    assert [s.kind for s in sections] == [SectionKind.BODY]


def test_cited_quotes_are_found_only_with_a_citation() -> None:
    cited = "Kama alivyosema “kilimo ni uti wa mgongo wa uchumi” (Nyerere, 1967: 12) tunakubali."
    narrative = "Mbwana (2019) anasema “wakulima wanahitaji mbegu bora zaidi” katika ripoti."
    uncited = "Wengi husema “kilimo ni uti wa mgongo wa uchumi” bila ushahidi."
    text = "\n\n".join([cited, narrative, uncited])
    section = SectionSpan(SectionKind.BODY, Span(0, len(text)), excluded=False)
    quotes = find_cited_quotes(text, [section])
    assert [text[q.span.start : q.span.end] for q in quotes] == [
        "“kilimo ni uti wa mgongo wa uchumi”",
        "“wakulima wanahitaji mbegu bora zaidi”",
    ]
    assert {q.reason for q in quotes} == {QUOTED_AND_CITED}


def test_quotes_in_excluded_sections_are_ignored() -> None:
    text = "“kilimo ni uti wa mgongo wa uchumi” (Nyerere, 1967)"
    section = SectionSpan(SectionKind.REFERENCES, Span(0, len(text)), excluded=True)
    assert find_cited_quotes(text, [section]) == []


def test_chapter_after_chapter_references_is_body_again() -> None:
    paragraphs = [
        ("SURA YA KWANZA", None, False),
        (PROSE_SW, None, False),
        ("MAREJELEO", None, False),
        ("Mbwana, J. (2019). Kilimo. Dar es Salaam: TUKI.", None, False),
        ("SURA YA PILI", None, False),
        (PROSE_SW, None, False),
    ]
    sections = find_sections(assemble(paragraphs, page_count=None))
    assert [(s.kind, s.excluded) for s in sections] == [
        (SectionKind.BODY, False),
        (SectionKind.REFERENCES, True),
        (SectionKind.BODY, False),
    ]

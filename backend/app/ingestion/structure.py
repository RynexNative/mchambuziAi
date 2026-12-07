"""Rule-based structure analysis: sections, exclusions and properly cited quotations.

Headings are recognised in English and Kiswahili. Rules come first (CLAUDE.md section 4); an LLM
fallback for unclear documents can be added later behind the same function signature.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import SectionKind
from app.ingestion.types import ExcludedSpan, ExtractedText, Paragraph, SectionSpan, Span

# --- headings --------------------------------------------------------------------------------

FRONT_MATTER = "front_matter"  # exclusion reason for declarations, acknowledgements, lists, ...

_EXACT_HEADINGS: dict[str, SectionKind | str] = {
    **dict.fromkeys(
        ["table of contents", "contents", "yaliyomo", "jedwali la yaliyomo", "orodha ya yaliyomo"],
        SectionKind.TOC,
    ),
    **dict.fromkeys(["abstract", "ikisiri", "muhtasari"], SectionKind.ABSTRACT),
    **dict.fromkeys(
        [
            "references",
            "reference list",
            "list of references",
            "bibliography",
            "works cited",
            "references and bibliography",
            "marejeleo",
            "marejeo",
            "orodha ya marejeleo",
            "orodha ya marejeo",
            "bibliografia",
        ],
        SectionKind.REFERENCES,
    ),
    **dict.fromkeys(
        [
            "declaration",
            "certification",
            "copyright",
            "statement of copyright",
            "acknowledgement",
            "acknowledgements",
            "acknowledgment",
            "acknowledgments",
            "dedication",
            "list of tables",
            "list of figures",
            "list of abbreviations",
            "abbreviations",
            "acronyms",
            "list of abbreviations and acronyms",
            "tamko",
            "uthibitisho",
            "hakimiliki",
            "shukrani",
            "tabaruku",
            "orodha ya majedwali",
            "orodha ya michoro",
            "orodha ya vifupisho",
            "vifupisho",
        ],
        FRONT_MATTER,
    ),
    **dict.fromkeys(["introduction", "utangulizi"], SectionKind.BODY),
}
_APPENDIX = re.compile(r"^(?:appendix|appendices|kiambatisho|viambatisho)\b")
_CHAPTER_NUMBER = (
    r"\d{1,2}|[ivx]{1,5}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
    r"|kwanza|moja|pili|mbili|tatu|nne|tano|sita|saba|nane|tisa|kumi(?:\s+na\s+\w+)?"
)
_CHAPTER = re.compile(
    rf"^(?:chapter|sura)\s+(?:ya\s+)?(?:{_CHAPTER_NUMBER})\b(?:\s*[:.\-–]\s*.*)?$"
)
_NUMBERING = re.compile(r"^(?:\d+(?:\.\d+)*\.?|[ivxlc]+\.)\s+")
_TOC_LINE = re.compile(r"(?:\.{3,}|…|\s)\s*\d{1,4}$")
MAX_HEADING_WORDS = 8

# Caps that stop a misread heading from excluding real thesis text.
MAX_TITLE_PAGE_WORDS = 150
MAX_FRONT_MATTER_WORDS = 600
MIN_PROSE_WORDS = 15  # a paragraph this long inside a TOC means the TOC is over

EXCLUDED_KINDS = {SectionKind.TITLE_PAGE, SectionKind.TOC, SectionKind.REFERENCES}
# These only exist before the first chapter. Later, "5.1 Muhtasari" is a chapter subsection.
FRONT_KINDS = {SectionKind.TOC, SectionKind.ABSTRACT, FRONT_MATTER}


def heading_kind(paragraph_text: str) -> SectionKind | str | None:
    """Section kind a heading starts, FRONT_MATTER, or None if it is not a known heading."""
    if len(paragraph_text.split()) > MAX_HEADING_WORDS or _TOC_LINE.search(paragraph_text):
        return None
    key = _NUMBERING.sub("", paragraph_text.lower()).strip(" :.-–")
    if key in _EXACT_HEADINGS:
        return _EXACT_HEADINGS[key]
    if _APPENDIX.match(key):
        return SectionKind.APPENDIX
    if _CHAPTER.match(key):
        return SectionKind.BODY
    return None


# --- sections --------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Label:
    kind: SectionKind
    front_matter: bool = False


def find_sections(extracted: ExtractedText) -> list[SectionSpan]:
    """Label every paragraph, then merge runs of the same label into contiguous sections."""
    paragraphs = extracted.paragraphs
    texts = [extracted.text[p.span.start : p.span.end] for p in paragraphs]
    labels = _label_paragraphs(paragraphs, texts)
    return _merge(paragraphs, labels, len(extracted.text))


def _label_paragraphs(paragraphs: Sequence[Paragraph], texts: Sequence[str]) -> list[_Label]:
    labels = [_Label(SectionKind.BODY)] * len(paragraphs)
    headings = [heading_kind(t) for t in texts]
    title_end = _title_page_end(paragraphs, texts, headings)
    labels[:title_end] = [_Label(SectionKind.TITLE_PAGE)] * title_end

    current = _Label(SectionKind.BODY)
    section_words = 0
    body_started = False
    i = title_end
    while i < len(paragraphs):
        found = headings[i]
        if found in FRONT_KINDS and body_started:
            found = None
        if found is not None:
            body_started = body_started or found is SectionKind.BODY
            current = _label_for(found)
            section_words = 0
            if current.kind is SectionKind.TOC:
                end = _toc_end(texts, headings, i)
                labels[i:end] = [current] * (end - i)
                current, i = _Label(SectionKind.BODY), end
                continue
        section_words += len(texts[i].split())
        if current.front_matter and section_words > MAX_FRONT_MATTER_WORDS:
            current = _Label(SectionKind.BODY)  # a heading was misread; stop excluding
        labels[i] = current
        i += 1
    return labels


def _label_for(found: SectionKind | str) -> _Label:
    if isinstance(found, SectionKind):
        return _Label(found)
    return _Label(SectionKind.OTHER, front_matter=True)


def _title_page_end(
    paragraphs: Sequence[Paragraph], texts: Sequence[str], headings: Sequence[object]
) -> int:
    """Paragraphs before the first heading, on page 1 (PDF), if short enough to be a title page."""
    end = 0
    words = 0
    for paragraph, text, heading in zip(paragraphs, texts, headings, strict=True):
        if heading is not None or (paragraph.is_heading and end > 0) or (paragraph.page or 1) > 1:
            break
        words += len(text.split())
        end += 1
    no_later_heading = all(h is None for h in headings[end:])
    if end == len(paragraphs) or no_later_heading or words > MAX_TITLE_PAGE_WORDS:
        return 0
    return end


def _toc_end(texts: Sequence[str], headings: Sequence[object], start: int) -> int:
    """The TOC lists headings too, so it ends at the last heading before the first prose."""
    for j in range(start + 1, len(texts)):
        if len(texts[j].split()) >= MIN_PROSE_WORDS and not _TOC_LINE.search(texts[j]):
            for k in range(j - 1, start, -1):
                if headings[k] is not None:
                    return k
            return j
    return len(texts)


def _merge(
    paragraphs: Sequence[Paragraph], labels: Sequence[_Label], text_length: int
) -> list[SectionSpan]:
    sections: list[SectionSpan] = []
    starts = [i for i in range(len(labels)) if i == 0 or labels[i] != labels[i - 1]]
    for n, i in enumerate(starts):
        start = 0 if n == 0 else paragraphs[i].span.start
        end = paragraphs[starts[n + 1]].span.start if n + 1 < len(starts) else text_length
        label = labels[i]
        excluded = label.kind in EXCLUDED_KINDS or label.front_matter
        sections.append(SectionSpan(label.kind, Span(start, end), excluded))
    return sections


def exclusion_reason(section: SectionSpan) -> str:
    return FRONT_MATTER if section.kind is SectionKind.OTHER else section.kind.value


# --- cited quotations ------------------------------------------------------------------------

QUOTED_AND_CITED = "quoted_and_cited"
_QUOTE = re.compile(r"“[^”\n]{3,2000}”|\"[^\"\n]{3,2000}\"|‘[^’\n]{12,2000}’")
_YEAR = r"(?:1[89]|20)\d{2}[a-z]?"
_PAGE = r"(?:\s*[:,]\s*(?:pp?\.|uk\.|ukurasa)?\s*\d+(?:\s*[-–]\s*\d+)?)?"
# (Author, 2019: 23), (Author et al. 2019), (Author & Other, 2019, p. 4), [12], [3, 4]
_PAREN_CITATION = re.compile(
    rf"^\s*[,.;]?\s*(?:\([^()]{{0,120}}?{_YEAR}{_PAGE}\s*\)|\[\d+(?:\s*[,–-]\s*\d+)*\]"
    rf"|\((?:pp?\.|uk\.)\s*\d+(?:\s*[-–]\s*\d+)?\))"
)
# Author (2019) says / Author na wenzake (2019:23) anasema
_NARRATIVE_CITATION = re.compile(
    rf"[A-Z][\w'’\-]+[^.()]{{0,60}}\(\s*{_YEAR}{_PAGE}\s*\)[^.]{{0,80}}$"
)
CITATION_LOOKAHEAD = 140
CITATION_LOOKBEHIND = 160


def find_cited_quotes(text: str, sections: Sequence[SectionSpan]) -> list[ExcludedSpan]:
    """Quotations that carry a citation right before or after them (CLAUDE.md principle 4)."""
    spans: list[ExcludedSpan] = []
    for section in sections:
        if section.excluded:
            continue
        for match in _QUOTE.finditer(text, section.span.start, section.span.end):
            after = text[match.end() : match.end() + CITATION_LOOKAHEAD]
            before = text[
                max(section.span.start, match.start() - CITATION_LOOKBEHIND) : match.start()
            ]
            if _PAREN_CITATION.match(after) or _NARRATIVE_CITATION.search(before):
                spans.append(ExcludedSpan(Span(match.start(), match.end()), QUOTED_AND_CITED))
    return spans

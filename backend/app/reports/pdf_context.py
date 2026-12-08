"""What the PDF report shows, prepared from the Report contract (pure; no database, no HTML).

Wording follows CLAUDE.md principle 1: neutral labels, no "guilty" or "cheated", and the AI's
output is always marked as needing human review.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.enums import MatchType, SourceType, Verdict
from app.schemas.match import MatchRead
from app.schemas.report import Report, SourceSummary

MATCH_TYPE_LABELS: Mapping[MatchType, str] = {
    MatchType.EXACT: "Exact copy",
    MatchType.PARAPHRASE: "Paraphrase",
    MatchType.TRANSLATION: "Translation (English ↔ Kiswahili)",
}
VERDICT_LABELS: Mapping[Verdict, str] = {
    Verdict.PLAGIARISM: "AI assessment: likely unattributed",
    Verdict.UNVERIFIED: "Not reviewed by AI",
    Verdict.PROPERLY_CITED: "AI assessment: properly cited",
    Verdict.COMMON_ACADEMIC_PHRASE: "AI assessment: common academic phrase",
    Verdict.FALSE_MATCH: "AI assessment: not a real match",
}
SOURCE_TYPE_LABELS: Mapping[SourceType, str] = {
    SourceType.REPOSITORY: "Thesis library",
    SourceType.OPENALEX: "OpenAlex",
    SourceType.CROSSREF: "Crossref",
    SourceType.CORE: "CORE",
    SourceType.SEMANTIC_SCHOLAR: "Semantic Scholar",
    SourceType.WEB: "Web",
}
NOT_COVERED = "Paywalled journal full text is not covered."
TYPE_ORDER = (MatchType.EXACT, MatchType.PARAPHRASE, MatchType.TRANSLATION)


@dataclass(frozen=True)
class PdfSource:
    number: int
    label: str
    kind: str
    link: str | None
    matched_words: int
    percent: float


@dataclass(frozen=True)
class PdfPassage:
    source_number: int
    match_type: str
    verdict: str
    similarity_percent: int
    submitted_text: str
    source_text: str
    explanation: str | None  # AI-written; shown as such
    number: int | None = None  # the web report's comment number
    note: str = ""  # the AI explanation, or a note from the automatic check
    note_by_ai: bool = False


@dataclass(frozen=True)
class PdfTypeShare:
    key: str
    label: str
    percent: float


@dataclass(frozen=True)
class PdfReport:
    title: str
    filename: str
    analysed_at: str
    generated_at: str
    similarity_percent: float
    total_words: int
    matched_words: int
    by_type: list[tuple[str, float]]
    sources: list[PdfSource]
    passages: list[PdfPassage]
    excluded_by_reviewer: int
    coverage: list[str]
    settings: list[str]
    disclaimer: str
    overview: PdfOverview | None = None
    types: list[PdfTypeShare] | None = None
    reference: str = ""  # short analysis id, to find the analysis again


@dataclass(frozen=True)
class PdfOverview:
    text: str
    points: list[str]
    note: str  # who wrote it, and whether the score has changed since


def source_link(source_type: SourceType, ref: str) -> str | None:
    """A clickable link for DOIs and URLs; repository documents have none."""
    if source_type is SourceType.REPOSITORY:
        return None
    if ref.startswith(("http://", "https://")):
        return ref
    if ref.startswith("10."):
        return f"https://doi.org/{ref}"
    return None


def number_sources(sources: Sequence[SourceSummary]) -> dict[tuple[SourceType, str], int]:
    """[1], [2], ... in the order of the report (largest share first)."""
    return {(s.source_type, s.source_ref): n for n, s in enumerate(sources, start=1)}


def to_pdf_source(number: int, source: SourceSummary) -> PdfSource:
    return PdfSource(
        number=number,
        label=source.source_title or source.source_ref,
        kind=SOURCE_TYPE_LABELS[source.source_type],
        link=source_link(source.source_type, source.source_ref),
        matched_words=source.matched_words,
        percent=source.percent,
    )


def passage_note(match: MatchRead, submitted: str) -> str:
    """What the margin comment of the web report says when the AI wrote nothing."""
    if match.match_type == MatchType.EXACT:
        return f"These {len(submitted.split())} words appear word for word in the source."
    return (
        f"The meaning is {round(match.similarity * 100)}% similar to the source. The AI did "
        "not review this passage; compare the two yourself."
    )


def to_pdf_passage(
    match: MatchRead, source_number: int, text: str, number: int | None = None
) -> PdfPassage:
    submitted = text[match.start_char : match.end_char]
    return PdfPassage(
        source_number=source_number,
        match_type=MATCH_TYPE_LABELS[match.match_type],
        verdict=VERDICT_LABELS[match.verdict],
        similarity_percent=round(match.similarity * 100),
        submitted_text=submitted,
        source_text=match.source_text,
        explanation=match.explanation,
        number=number,
        note=match.explanation or passage_note(match, submitted),
        note_by_ai=match.explanation is not None,
    )


def coverage_lines(snapshot: Mapping[str, Any]) -> list[str]:
    """What was compared, what was skipped and whether the AI reviewed the matches."""
    lines = [_library_line(snapshot)]
    lines.append(_external_line(snapshot.get("external_result")))
    lines.append(
        _verification_line(snapshot.get("verification"), snapshot.get("verification_result"))
    )
    lines.append(NOT_COVERED)
    return lines


def _library_line(snapshot: Mapping[str, Any]) -> str:
    count = snapshot.get("repository_documents", 0)
    categories = snapshot.get("library_categories")
    if not categories:
        return f"Thesis library: {count} documents (the whole library)."
    names = ", ".join(c["name"] for c in categories)
    return (
        f"Thesis library: {count} documents, only in the categories {names}. "
        "Copying from theses in other categories cannot appear in this report."
    )


def _external_line(result: Mapping[str, Any] | None) -> str:
    if not result or result.get("status") == "disabled":
        return "Open academic sources: not searched (switched off)."
    if result.get("status") == "no_queries":
        return "Open academic sources: not searched (no usable search terms)."
    parts = []
    for name, status in sorted(result.get("sources", {}).items()):
        if status.get("error"):
            parts.append(f"{name} skipped (unavailable)")
        else:
            parts.append(f"{name} {status.get('records', 0)} works")
    return "Open academic sources: " + (", ".join(parts) or "none") + "."


def _verification_line(settings: Mapping[str, Any] | None, result: Mapping[str, Any] | None) -> str:
    if not settings:
        return "AI review: not part of this analysis."
    status = (result or {}).get("status")
    if status == "unavailable":
        return "AI review: unavailable; paraphrase and translation matches are not reviewed."
    if status == "not_needed":
        return "AI review: not needed (no paraphrase or translation matches)."
    model = f"{settings.get('provider')} / {settings.get('model')}"
    return f"AI review: {model} (its assessments need human review)."


def settings_lines(snapshot: Mapping[str, Any]) -> list[str]:
    """Models and thresholds used (CLAUDE.md principle 5: reproducibility)."""
    exact = snapshot.get("exact", {})
    semantic = snapshot.get("semantic", {})
    verification = snapshot.get("verification", {})
    lines = [
        f"Exact match: {exact.get('method')}, {exact.get('shingle_size')}-word shingles, "
        f"at least {exact.get('min_match_words')} words.",
        f"Meaning match: {semantic.get('embedding_model')} "
        f"(revision {semantic.get('embedding_revision') or 'unknown'}), "
        f"threshold {semantic.get('candidate_threshold')}.",
    ]
    if verification:
        lines.append(
            f"AI review: {verification.get('provider')} {verification.get('model')}, "
            f"prompt {verification.get('prompt_version')}."
        )
    return lines


def format_time(moment: datetime | None) -> str:
    return moment.strftime("%d %B %Y, %H:%M UTC") if moment else "—"


def build_pdf_report(
    report: Report,
    *,
    title: str,
    filename: str,
    text: str,
    snapshot: Mapping[str, Any],
    analysed_at: datetime | None,
    generated_at: datetime,
    excluded_by_reviewer: int,
    passage_numbers: Mapping[UUID, int] | None = None,
    reference: str = "",
) -> PdfReport:
    """`passage_numbers` are the web report's comment numbers (the AI overview uses them)."""
    numbers = number_sources(report.by_source)
    by_number = passage_numbers or {
        m.id: n for n, m in enumerate(sorted(report.matches, key=lambda m: m.start_char), 1)
    }
    return PdfReport(
        title=title,
        filename=filename,
        analysed_at=format_time(analysed_at),
        generated_at=format_time(generated_at),
        similarity_percent=report.similarity_percent,
        total_words=report.total_words,
        matched_words=report.matched_words,
        by_type=[(MATCH_TYPE_LABELS[t], p) for t, p in report.by_type.items()],
        sources=[
            to_pdf_source(numbers[(s.source_type, s.source_ref)], s) for s in report.by_source
        ],
        passages=[
            to_pdf_passage(m, numbers[(m.source_type, m.source_ref)], text, by_number.get(m.id))
            for m in report.matches
            if (m.source_type, m.source_ref) in numbers
        ],
        excluded_by_reviewer=excluded_by_reviewer,
        coverage=coverage_lines(snapshot),
        settings=settings_lines(snapshot),
        disclaimer=report.disclaimer,
        overview=pdf_overview(snapshot, report.similarity_percent),
        types=[
            PdfTypeShare(t.value, MATCH_TYPE_LABELS[t], report.by_type.get(t, 0.0))
            for t in TYPE_ORDER
        ],
        reference=reference,
    )


def pdf_overview(snapshot: Mapping[str, Any], similarity_percent: float) -> PdfOverview | None:
    """The AI overview, when the analysis has one."""
    summary = snapshot.get("summary") or {}
    if summary.get("status") != "completed" or not summary.get("overview"):
        return None
    note = (
        f"Written by an AI model ({summary.get('model')}) from the report's figures and flagged "
        "passages. It points the reviewer to what to check; it does not decide anything."
    )
    if abs(summary.get("similarity_percent", similarity_percent) - similarity_percent) >= 0.05:
        note += (
            f" It was written when the similarity was {summary['similarity_percent']:.1f}%; "
            "the reviewer has changed the report since."
        )
    points = list(summary.get("points") or [])
    return PdfOverview(text=summary["overview"], points=points, note=note)

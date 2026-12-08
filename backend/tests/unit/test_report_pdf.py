import uuid
from datetime import UTC, datetime

from app.domain.enums import MatchType, SourceType, Verdict
from app.reports.export import pdf_filename
from app.reports.pdf import render_html
from app.reports.pdf_context import PdfReport, build_pdf_report, coverage_lines, source_link
from app.schemas.match import MatchRead
from app.schemas.report import REPORT_DISCLAIMER, Report, SourceSummary

TEXT = "Utangulizi. <script>alert(1)</script> Walimu wa shule za vijijini waliripoti uhaba."
SUSPECT = "Walimu wa shule za vijijini waliripoti uhaba."
ANALYSIS = uuid.uuid4()


def a_match(source_ref: str, source_type: SourceType, phrase: str = SUSPECT) -> MatchRead:
    start = TEXT.index(phrase)
    return MatchRead(
        id=uuid.uuid4(),
        analysis_id=ANALYSIS,
        chunk_id=uuid.uuid4(),
        start_char=start,
        end_char=start + len(phrase),
        source_type=source_type,
        source_ref=source_ref,
        source_title=None,
        source_text="Teachers in rural schools reported shortages.",
        match_type=MatchType.TRANSLATION,
        similarity=0.874,
        verdict=Verdict.PLAGIARISM,
        confidence=0.8,
        explanation="Same finding, translated.",
        excluded_by_user=False,
    )


def a_report(*matches: MatchRead) -> Report:
    sources = [
        SourceSummary(
            source_type=m.source_type,
            source_ref=m.source_ref,
            source_title=None,
            matched_words=7,
            percent=70.0,
        )
        for m in matches
    ]
    return Report(
        analysis_id=ANALYSIS,
        similarity_percent=70.0,
        total_words=10,
        matched_words=7,
        by_source=sources,
        by_type={MatchType.EXACT: 0.0, MatchType.TRANSLATION: 70.0, MatchType.PARAPHRASE: 0.0},
        matches=list(matches),
    )


def pdf_report(report: Report, snapshot: dict | None = None) -> PdfReport:
    return build_pdf_report(
        report,
        title="Tasnifu ya Majaribio",
        filename="tasnifu.docx",
        text=TEXT,
        snapshot=snapshot or {},
        analysed_at=None,
        generated_at=datetime(2026, 12, 7, 12, 0, tzinfo=UTC),
        excluded_by_reviewer=2,
    )


def test_source_links() -> None:
    assert source_link(SourceType.CROSSREF, "10.1/x") == "https://doi.org/10.1/x"
    assert source_link(SourceType.CORE, "https://core.ac.uk/1") == "https://core.ac.uk/1"
    assert source_link(SourceType.REPOSITORY, "10.1/x") is None


def test_passages_carry_the_source_number_and_submitted_text() -> None:
    first = a_match("10.1/a", SourceType.OPENALEX)
    second = a_match("doc-b", SourceType.REPOSITORY)
    result = pdf_report(a_report(first, second))
    assert [s.number for s in result.sources] == [1, 2]
    assert [p.source_number for p in result.passages] == [1, 2]
    assert result.passages[0].submitted_text == SUSPECT
    assert result.passages[0].similarity_percent == 87
    assert result.passages[0].verdict == "AI assessment: likely unattributed"


def test_coverage_reports_skipped_sources_and_missing_ai() -> None:
    lines = coverage_lines(
        {
            "repository_documents": 12,
            "external_result": {
                "status": "completed",
                "sources": {
                    "crossref": {"records": 4, "error": None},
                    "openalex": {"records": 0, "error": "rate limited"},
                },
            },
            "verification": {"provider": "ollama", "model": "gemma3:27b"},
            "verification_result": {"status": "unavailable"},
        }
    )
    assert lines[0] == "Thesis library: 12 documents (the whole library)."
    assert lines[1] == "Open academic sources: crossref 4 works, openalex skipped (unavailable)."
    assert lines[2].startswith("AI review: unavailable")
    assert lines[3] == "Paywalled journal full text is not covered."


def test_coverage_names_the_categories_an_analysis_was_narrowed_to() -> None:
    lines = coverage_lines(
        {
            "repository_documents": 3,
            "library_categories": [{"id": "x", "name": "Elimu"}, {"id": "y", "name": "Kilimo"}],
        }
    )
    assert lines[0].startswith("Thesis library: 3 documents, only in the categories Elimu, Kilimo.")
    assert "other categories cannot appear" in lines[0]


def test_html_escapes_document_text() -> None:
    html = render_html(pdf_report(a_report(a_match("10.1/a", SourceType.OPENALEX, TEXT))))
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert REPORT_DISCLAIMER not in html  # left out of the PDF by decision (CLAUDE.md principle 1)
    assert "similarity report" not in html.lower()  # the owner asked for the label to go
    assert "Adjusted by the reviewer: 2 match(es) excluded." in html
    for word in ("guilty", "cheated"):
        assert word not in html.lower()


def test_pdf_filename_is_header_safe() -> None:
    assert pdf_filename('Tasnifu ya Mwaka 2024 "final".docx') == (
        "similarity-report-Tasnifu-ya-Mwaka-2024-final.pdf"
    )
    assert pdf_filename("ŝŝ.pdf") == "similarity-report-document.pdf"


def test_the_ai_overview_is_shown_and_says_when_the_score_changed() -> None:
    report = a_report(a_match("10.1/a", SourceType.OPENALEX))
    summary = {
        "status": "completed",
        "model": "gemma3:27b",
        "overview": "Similarity comes from one <b>source</b>.",
        "points": ["Check passage 1."],
        "similarity_percent": report.similarity_percent,
    }
    html = render_html(pdf_report(report, {"summary": summary}))
    assert "AI overview" in html
    assert "&lt;b&gt;source&lt;/b&gt;" in html
    assert "Check passage 1." in html
    assert "gemma3:27b" in html
    assert "has changed the report since" not in html

    changed = {**summary, "similarity_percent": report.similarity_percent + 10}
    assert "has changed the report since" in render_html(pdf_report(report, {"summary": changed}))
    for status in ("unavailable", "invalid", "not_needed"):
        html = render_html(pdf_report(report, {"summary": {**summary, "status": status}}))
        assert "AI overview" not in html


def test_every_passage_has_a_numbered_comment() -> None:
    match = a_match("10.1/a", SourceType.OPENALEX)
    [passage] = pdf_report(a_report(match)).passages
    assert passage.number == 1
    assert passage.note  # the AI explanation, or a note from the automatic check
    assert passage.note_by_ai == (match.explanation is not None)


def test_only_the_percentages_are_in_colour() -> None:
    html = render_html(pdf_report(a_report(a_match("10.1/a", SourceType.OPENALEX))))
    assert 'class="score-value"' in html  # red in the stylesheet, whatever the score
    assert 'class="seg' not in html
    for key in ("exact", "paraphrase", "translation"):  # each share has its swatch colour
        assert f'<tr class="{key}">' in html

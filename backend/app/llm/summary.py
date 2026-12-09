"""An LLM overview of a whole report: what the reviewer should look at first.

The LLM never sees the document. It gets the report's figures and the flagged passages that
are already short (CLAUDE.md principle 3): match type, source title, similarity, the verdict and
explanation the verification step gave, and a short excerpt. The overview assists a reviewer; it
never says whether plagiarism took place (principle 1).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.llm.base import LLM, ask_json
from app.llm.verify import EXPLANATION_LANGUAGES
from app.schemas.match import MatchRead
from app.schemas.report import Report

PROMPT_VERSION = "summary_v1"
PROMPTS = Path(__file__).parent / "prompts"
MAX_PASSAGES = 12  # the longest passages; enough to see a pattern, small enough for a local model
EXCERPT_CHARS = 280
MAX_SOURCES = 8


class DocumentSummary(BaseModel):
    overview: str = Field(min_length=1, max_length=1200)
    points: list[str] = Field(default_factory=list, max_length=4)

    def cleaned(self) -> DocumentSummary:
        points = [p.strip()[:300] for p in self.points if p.strip()]
        return DocumentSummary(overview=self.overview.strip(), points=points)


@cache
def prompt(part: Literal["system", "user"]) -> str:
    return (PROMPTS / f"{PROMPT_VERSION}.{part}.md").read_text(encoding="utf-8")


def excerpt(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= EXCERPT_CHARS:
        return text
    return text[:EXCERPT_CHARS].rsplit(" ", 1)[0] + " [...]"


def _source_name(match: MatchRead) -> str:
    return match.source_title or match.source_ref


def user_message(
    report: Report,
    text: str,
    set_aside: Sequence[MatchRead],
    coverage: Sequence[str],
    explanation_language: str,
) -> str:
    """`text` is the document's extracted text; only the flagged passages are cut from it."""
    types = ", ".join(f"{name} {percent:.1f}%" for name, percent in report.by_type.items())
    sources = "\n".join(
        f"- {s.source_title or s.source_ref} ({s.source_type.value}): {s.percent:.1f}%"
        for s in report.by_source[:MAX_SOURCES]
    )
    # Numbered like the report viewer's comments: every counted match in document order.
    numbered = list(enumerate(sorted(report.matches, key=lambda m: m.start_char), start=1))
    longest = sorted(numbered, key=lambda item: item[1].end_char - item[1].start_char)[::-1]
    passages = []
    for number, match in sorted(longest[:MAX_PASSAGES], key=lambda item: item[0]):
        lines = [
            f"{number}. {match.match_type.value}, similarity {match.similarity:.2f}, "
            f"source: {_source_name(match)}",
            f"   verification: {match.verdict.value}",
            f"   excerpt: {excerpt(text[match.start_char : match.end_char])}",
        ]
        if match.explanation:
            lines.insert(2, f"   explanation: {match.explanation}")
        passages.append("\n".join(lines))
    aside = Counter(m.verdict.value for m in set_aside)
    return prompt("user").format(
        similarity=f"{report.similarity_percent:.1f}",
        matched_words=report.matched_words,
        total_words=report.total_words,
        types=types or "none",
        sources=sources or "- none",
        counted=len(report.matches),
        shown=len(passages),
        passages="\n".join(passages) or "none",
        set_aside=", ".join(f"{verdict} {n}" for verdict, n in sorted(aside.items())) or "none",
        coverage="\n".join(f"- {line}" for line in coverage) or "- not recorded",
        explanation_language=EXPLANATION_LANGUAGES[explanation_language],
    )


def summarize_report(
    llm: LLM,
    report: Report,
    text: str,
    set_aside: Sequence[MatchRead],
    coverage: Sequence[str],
    explanation_language: str = "en",
) -> DocumentSummary | None:
    """The overview, or None after invalid output twice. Raises LLMError when the provider is
    unavailable."""
    message = user_message(report, text, set_aside, coverage, explanation_language)
    answer = ask_json(llm, prompt("system"), message, DocumentSummary)
    return answer.cleaned() if answer else None


def summary_snapshot(
    status: str, report: Report, llm: LLM | None, summary: DocumentSummary | None = None
) -> dict[str, Any]:
    """What `config_snapshot["summary"]` stores. `similarity_percent` is the score the overview
    was written for, so the viewer can say when exclusions have changed it since."""
    return {
        "status": status,  # completed | invalid | unavailable | not_needed
        "prompt_version": PROMPT_VERSION,
        "provider": llm.provider if llm else None,
        "model": llm.model if llm else None,
        "similarity_percent": report.similarity_percent,
        "overview": summary.overview if summary else None,
        "points": summary.points if summary else [],
    }

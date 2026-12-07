"""Builds the Report contract of a completed analysis from what is stored in the database.

The score is recomputed on every request, so excluding a match or a source shows at once and
the stored matches stay the single source of truth.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.detection.scoring import Interval, ScoredMatch, counts_toward_score, score
from app.models.analysis import Analysis
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.match import Match
from app.schemas.match import MatchRead
from app.schemas.report import Report, SourceSummary


def document_text(session: Session, document_id: uuid.UUID) -> str:
    return session.scalar(select(Document.extracted_text).where(Document.id == document_id)) or ""


def counted_spans(session: Session, document_id: uuid.UUID) -> list[Interval]:
    """Spans of the non-excluded chunks: the text the score is measured against."""
    rows = session.execute(
        select(Chunk.start_char, Chunk.end_char).where(
            Chunk.document_id == document_id, ~Chunk.excluded
        )
    )
    return [(start, end) for start, end in rows]


def scoring_matches(session: Session, analysis_id: uuid.UUID) -> list[Match]:
    """Matches that count, in document order."""
    matches = session.scalars(
        select(Match)
        .where(Match.analysis_id == analysis_id)
        .order_by(Match.start_char, Match.end_char, Match.id)
    )
    return [m for m in matches if counts_toward_score(m.verdict, m.excluded_by_user)]


def to_scored(match: Match) -> ScoredMatch:
    return ScoredMatch(
        start=match.start_char,
        end=match.end_char,
        source_type=match.source_type,
        source_ref=match.source_ref,
        source_title=match.source_title,
        match_type=match.match_type,
    )


def report_from(
    analysis: Analysis, text: str, spans: Sequence[Interval], matches: Sequence[Match]
) -> Report:
    result = score(text, spans, [to_scored(m) for m in matches])
    return Report(
        analysis_id=analysis.id,
        similarity_percent=result.similarity_percent,
        total_words=result.total_words,
        matched_words=result.matched_words,
        by_source=[
            SourceSummary(
                source_type=s.source_type,
                source_ref=s.source_ref,
                source_title=s.source_title,
                matched_words=s.matched_words,
                percent=s.percent,
            )
            for s in result.by_source
        ],
        by_type=result.by_type,
        matches=[MatchRead.model_validate(m) for m in matches],
    )


def build_report(session: Session, analysis: Analysis) -> Report:
    return report_from(
        analysis,
        document_text(session, analysis.document_id),
        counted_spans(session, analysis.document_id),
        scoring_matches(session, analysis.id),
    )

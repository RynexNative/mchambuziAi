"""Gathers what the PDF needs from the database and renders it."""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.detection.scoring import SCORING_VERDICTS
from app.models.analysis import Analysis
from app.models.document import Document
from app.models.match import Match
from app.reports.builder import build_report, document_text
from app.reports.pdf import render_pdf
from app.reports.pdf_context import build_pdf_report

_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def excluded_count(session: Session, analysis: Analysis) -> int:
    return (
        session.scalar(
            select(func.count())
            .select_from(Match)
            .where(Match.analysis_id == analysis.id, Match.excluded_by_user)
        )
        or 0
    )


def passage_numbers(session: Session, analysis: Analysis) -> dict[uuid.UUID, int]:
    """Numbered like the web report's comments: every match the AI did not set aside, in
    document order; one the reviewer excluded keeps its number."""
    rows = session.execute(
        select(Match.id, Match.verdict)
        .where(Match.analysis_id == analysis.id)
        .order_by(Match.start_char, Match.end_char, Match.id)
    ).all()
    kept = [match_id for match_id, verdict in rows if verdict in SCORING_VERDICTS]
    return {match_id: number for number, match_id in enumerate(kept, start=1)}


def pdf_filename(document_filename: str) -> str:
    """ASCII-only, so it is safe in a Content-Disposition header."""
    stem = document_filename.rsplit(".", 1)[0]
    return f"similarity-report-{_UNSAFE.sub('-', stem).strip('-') or 'document'}.pdf"


def export_pdf(session: Session, analysis: Analysis, now: datetime) -> tuple[bytes, str]:
    """The PDF of the report as it stands now, including the reviewer's exclusions."""
    document = session.get_one(Document, analysis.document_id)
    report = build_pdf_report(
        build_report(session, analysis),
        title=document.title,
        filename=document.filename,
        text=document_text(session, document.id),
        snapshot=analysis.config_snapshot,
        analysed_at=analysis.completed_at,
        generated_at=now,
        excluded_by_reviewer=excluded_count(session, analysis),
        passage_numbers=passage_numbers(session, analysis),
        reference=str(analysis.id)[:8],
    )
    return render_pdf(report), pdf_filename(document.filename)

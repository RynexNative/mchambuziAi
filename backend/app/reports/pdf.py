"""PDF export: the report view model -> HTML (Jinja2) -> PDF (WeasyPrint)."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.reports.pdf_context import PdfReport

TEMPLATES = Path(__file__).parent / "templates"


@cache
def _environment() -> Environment:
    # Autoescape: passages come from uploaded documents and external sources.
    return Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render_html(report: PdfReport) -> str:
    return _environment().get_template("report.html").render(report=report)


def html_to_pdf(html: str) -> bytes:
    # Imported here: WeasyPrint loads Pango at import time, which only this export needs.
    from weasyprint import HTML

    pdf: bytes = HTML(string=html, base_url=str(TEMPLATES)).write_pdf()
    return pdf


def render_pdf(report: PdfReport) -> bytes:
    return html_to_pdf(render_html(report))

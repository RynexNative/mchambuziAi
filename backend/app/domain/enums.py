"""Closed sets of values from the data contracts (CLAUDE.md section 9).

Both the ORM models and the Pydantic schemas import from here, so the database
and the API can never disagree about allowed values.
"""

from enum import StrEnum


class MimeType(StrEnum):
    PDF = "application/pdf"
    DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class Language(StrEnum):
    EN = "en"
    SW = "sw"
    MIXED = "mixed"


class DocumentStatus(StrEnum):
    UPLOADED = "uploaded"
    EXTRACTED = "extracted"
    FAILED = "failed"


class SectionKind(StrEnum):
    TITLE_PAGE = "title_page"
    TOC = "toc"
    ABSTRACT = "abstract"
    BODY = "body"
    REFERENCES = "references"
    APPENDIX = "appendix"
    OTHER = "other"


class SourceType(StrEnum):
    REPOSITORY = "repository"
    OPENALEX = "openalex"
    CROSSREF = "crossref"
    CORE = "core"
    SEMANTIC_SCHOLAR = "semantic_scholar"
    WEB = "web"


class MatchType(StrEnum):
    EXACT = "exact"
    PARAPHRASE = "paraphrase"
    TRANSLATION = "translation"


class Verdict(StrEnum):
    PLAGIARISM = "plagiarism"
    COMMON_ACADEMIC_PHRASE = "common_academic_phrase"
    PROPERLY_CITED = "properly_cited"
    FALSE_MATCH = "false_match"
    UNVERIFIED = "unverified"


class AnalysisStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class UserRole(StrEnum):
    LECTURER = "lecturer"
    ADMIN = "admin"

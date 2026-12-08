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


class DocumentPurpose(StrEnum):
    """Why a document was uploaded. Fixed at upload; never changes."""

    CHECK = "check"  # to be checked: Documents, dashboards and usage statistics
    LIBRARY = "library"  # straight into the thesis library: a comparison source only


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
    ADMIN = "admin"  # institution admin
    PLATFORM_ADMIN = "platform_admin"  # runs the service: institutions, not their documents


class ActivityAction(StrEnum):
    """What a user did (audit log). Account actions are visible to platform admins too."""

    LOGIN = "login"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGED = "password_changed"
    USER_CREATED = "user_created"
    USER_UPDATED = "user_updated"
    USER_PASSWORD_RESET = "user_password_reset"
    INSTITUTION_CREATED = "institution_created"
    INSTITUTION_UPDATED = "institution_updated"
    DOCUMENT_UPLOADED = "document_uploaded"
    ANALYSIS_STARTED = "analysis_started"
    MATCH_EXCLUDED = "match_excluded"
    MATCH_INCLUDED = "match_included"
    SOURCE_EXCLUDED = "source_excluded"
    SOURCE_INCLUDED = "source_included"
    REPORT_EXPORTED = "report_exported"
    REPOSITORY_ADDED = "repository_added"
    REPOSITORY_REMOVED = "repository_removed"
    REPOSITORY_MOVED = "repository_moved"  # a library document moved to another category
    CATEGORY_CREATED = "category_created"
    CATEGORY_UPDATED = "category_updated"
    CATEGORY_DELETED = "category_deleted"


ACCOUNT_ACTIONS = frozenset(
    {
        ActivityAction.LOGIN,
        ActivityAction.LOGIN_FAILED,
        ActivityAction.PASSWORD_CHANGED,
        ActivityAction.USER_CREATED,
        ActivityAction.USER_UPDATED,
        ActivityAction.USER_PASSWORD_RESET,
        ActivityAction.INSTITUTION_CREATED,
        ActivityAction.INSTITUTION_UPDATED,
    }
)

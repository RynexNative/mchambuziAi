"""Report contract: the scored, human-facing result of an analysis."""

from uuid import UUID

from app.domain.enums import MatchType, SourceType
from app.schemas.base import ContractModel
from app.schemas.match import MatchRead
from app.schemas.types import Percent, WordCount

REPORT_DISCLAIMER = "This report assists; final judgement belongs to a human reviewer."


class SourceSummary(ContractModel):
    """How much one source contributes to the overall similarity."""

    source_type: SourceType
    source_ref: str
    source_title: str | None
    matched_words: WordCount
    percent: Percent


class Report(ContractModel):
    analysis_id: UUID
    similarity_percent: Percent
    total_words: WordCount  # non-excluded body words
    matched_words: WordCount
    by_source: list[SourceSummary]
    by_type: dict[MatchType, Percent]
    matches: list[MatchRead]  # verdict plagiarism/unverified, not excluded_by_user
    disclaimer: str = REPORT_DISCLAIMER

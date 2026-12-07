"""Match contract."""

from uuid import UUID

from app.domain.enums import MatchType, SourceType, Verdict
from app.schemas.base import ContractModel
from app.schemas.types import UnitInterval


class MatchRead(ContractModel):
    id: UUID
    analysis_id: UUID
    chunk_id: UUID  # suspect chunk in the submitted doc
    source_type: SourceType
    source_ref: str  # repository doc id, DOI, or URL
    source_title: str | None
    source_text: str  # the matching source passage
    match_type: MatchType
    similarity: UnitInterval  # exact: share of the chunk's words in copied runs; semantic: cosine
    verdict: Verdict
    confidence: UnitInterval | None
    explanation: str | None
    excluded_by_user: bool

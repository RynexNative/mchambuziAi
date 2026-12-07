"""Reviewer adjustments to a report (requests only; not CLAUDE.md contracts)."""

from pydantic import BaseModel, Field

from app.domain.enums import SourceType


class MatchUpdate(BaseModel):
    """PATCH /analyses/{id}/matches/{match_id}: leave a match out of the score, or put it back."""

    excluded_by_user: bool


class SourceExclusion(BaseModel):
    """POST /analyses/{id}/exclude-source: every match from one source, at once."""

    source_type: SourceType
    source_ref: str = Field(min_length=1, max_length=2048)
    excluded: bool = True  # False includes the source again

"""Chunk contract."""

from typing import Self
from uuid import UUID

from pydantic import NonNegativeInt, model_validator

from app.domain.enums import Language
from app.schemas.base import ContractModel
from app.schemas.types import CharOffset
from app.schemas.validators import ensure_valid_span


class ChunkRead(ContractModel):
    id: UUID
    document_id: UUID
    index: NonNegativeInt
    text: str
    start_char: CharOffset  # offsets in the document's full extracted text
    end_char: CharOffset
    language: Language
    excluded: bool  # inside references / proper quotation / etc.
    exclusion_reason: str | None

    @model_validator(mode="after")
    def _check_span(self) -> Self:
        ensure_valid_span(self.start_char, self.end_char)
        return self

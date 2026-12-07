"""Section contract."""

from typing import Self
from uuid import UUID

from pydantic import model_validator

from app.domain.enums import SectionKind
from app.schemas.base import ContractModel
from app.schemas.types import CharOffset
from app.schemas.validators import ensure_valid_span


class SectionRead(ContractModel):
    document_id: UUID
    kind: SectionKind
    start_char: CharOffset
    end_char: CharOffset
    excluded: bool

    @model_validator(mode="after")
    def _check_span(self) -> Self:
        ensure_valid_span(self.start_char, self.end_char)
        return self

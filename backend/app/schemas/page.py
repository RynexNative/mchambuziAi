"""Response wrappers for document text and paginated lists (not CLAUDE.md contracts)."""

from uuid import UUID

from pydantic import NonNegativeInt

from app.schemas.base import ContractModel
from app.schemas.chunk import ChunkRead
from app.schemas.match import MatchRead


class DocumentText(ContractModel):
    document_id: UUID
    text: str  # chunk and section offsets index this string


class ChunkPage(ContractModel):
    total: NonNegativeInt
    offset: NonNegativeInt
    limit: NonNegativeInt
    items: list[ChunkRead]


class MatchPage(ContractModel):
    total: NonNegativeInt
    offset: NonNegativeInt
    limit: NonNegativeInt
    items: list[MatchRead]

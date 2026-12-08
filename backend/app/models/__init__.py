"""ORM models. Importing this package registers every table on `Base.metadata`."""

from app.models.activity import ActivityEvent
from app.models.analysis import Analysis
from app.models.base import Base
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.embedding import SentenceEmbedding
from app.models.external_cache import ExternalCache
from app.models.fingerprint import ChunkFingerprint
from app.models.institution import Institution
from app.models.library_category import LibraryCategory
from app.models.match import Match
from app.models.section import Section
from app.models.user import User

__all__ = [
    "ActivityEvent",
    "Analysis",
    "Base",
    "Chunk",
    "ChunkFingerprint",
    "Document",
    "ExternalCache",
    "Institution",
    "LibraryCategory",
    "Match",
    "Section",
    "SentenceEmbedding",
    "User",
]

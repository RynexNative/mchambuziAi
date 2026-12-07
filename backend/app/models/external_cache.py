"""Cached responses from external sources (OpenAlex, Crossref, CORE).

Repeated searches are answered from here, so we stay inside rate limits and never pay twice
for the same query. Entries older than EXTERNAL_CACHE_DAYS are fetched again.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ExternalCache(Base):
    __tablename__ = "external_cache"

    # sha256 of source + query + parameters
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(32))
    query: Mapped[str] = mapped_column(String(500))
    records: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql")
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

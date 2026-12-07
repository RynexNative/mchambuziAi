"""CORE: open-access research papers, with full text for API-key holders (https://core.ac.uk).

Without a key CORE still answers searches, with abstracts only ("Not available for public API
users" in the full-text field).
"""

from __future__ import annotations

from typing import Any

import httpx2 as httpx

from app.domain.enums import SourceType
from app.sources.base import SourceError, SourceRecord, clean_text, doi_ref

BASE_URL = "https://api.core.ac.uk/v3"
NO_FULL_TEXT = "not available for public api users"


class Core:
    source_type = SourceType.CORE

    def __init__(self, client: httpx.Client, api_key: str = "") -> None:
        self._client = client
        self._api_key = api_key

    def search(self, query: str, limit: int) -> list[SourceRecord]:
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        try:
            response = self._client.get(
                f"{BASE_URL}/search/works/",
                params={"q": query, "limit": limit},
                headers=headers,
            )
            response.raise_for_status()
            results = response.json()["results"]
        except (httpx.HTTPError, KeyError, ValueError) as error:
            raise SourceError(f"core: {type(error).__name__}: {error}") from error
        return [record for work in results if (record := _record(work)) is not None]


def _record(work: dict[str, Any]) -> SourceRecord | None:
    full_text = clean_text(work.get("fullText"))
    if full_text.lower().startswith(NO_FULL_TEXT):
        full_text = ""
    abstract = clean_text(work.get("abstract"))
    if not abstract and not full_text:
        return None
    doi = doi_ref(work.get("doi"))
    core_id = str(work.get("id", ""))
    url = (
        f"https://doi.org/{doi}"
        if doi
        else work.get("downloadUrl") or (f"https://core.ac.uk/works/{core_id}" if core_id else None)
    )
    return SourceRecord(
        source_type=SourceType.CORE,
        ref=doi or url or f"core:{core_id}",
        title=work.get("title"),
        url=url,
        abstract=abstract,
        full_text=full_text,
    )

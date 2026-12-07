"""Crossref: DOIs, titles and (for some works) abstracts (https://www.crossref.org).

No key is needed. A `mailto` puts requests in Crossref's polite pool. Many works have no
abstract; those are skipped because there is nothing to compare.
"""

from __future__ import annotations

from typing import Any

import httpx2 as httpx

from app.domain.enums import SourceType
from app.sources.base import SourceError, SourceRecord, clean_text, doi_ref

BASE_URL = "https://api.crossref.org"


class Crossref:
    source_type = SourceType.CROSSREF

    def __init__(self, client: httpx.Client, mailto: str = "") -> None:
        self._client = client
        self._mailto = mailto

    def search(self, query: str, limit: int) -> list[SourceRecord]:
        params: dict[str, str | int] = {
            "query": query,
            "rows": limit,
            "select": "DOI,title,abstract,URL",
            "filter": "has-abstract:true",
        }
        if self._mailto:
            params["mailto"] = self._mailto
        try:
            response = self._client.get(f"{BASE_URL}/works", params=params)
            response.raise_for_status()
            items = response.json()["message"]["items"]
        except (httpx.HTTPError, KeyError, ValueError) as error:
            raise SourceError(f"crossref: {type(error).__name__}: {error}") from error
        return [record for item in items if (record := _record(item)) is not None]


def _record(item: dict[str, Any]) -> SourceRecord | None:
    abstract = clean_text(item.get("abstract"))
    doi = doi_ref(item.get("DOI"))
    if not abstract or not doi:
        return None
    titles = item.get("title") or []
    return SourceRecord(
        source_type=SourceType.CROSSREF,
        ref=doi,
        title=titles[0] if titles else None,
        url=item.get("URL") or f"https://doi.org/{doi}",
        abstract=abstract,
    )

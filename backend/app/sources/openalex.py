"""OpenAlex: metadata and abstracts of scholarly works (https://openalex.org).

Abstracts come as an inverted index (word -> positions) and are rebuilt here. OpenAlex needs a
free API key for real use; without one it allows a very small shared daily budget, so requests
then often fail with a rate-limit error, which only skips this source.
"""

from __future__ import annotations

from typing import Any

import httpx2 as httpx

from app.domain.enums import SourceType
from app.sources.base import SourceError, SourceRecord, clean_text, doi_ref

BASE_URL = "https://api.openalex.org"


class OpenAlex:
    source_type = SourceType.OPENALEX

    def __init__(self, client: httpx.Client, api_key: str = "", mailto: str = "") -> None:
        self._client = client
        self._api_key = api_key
        self._mailto = mailto

    def search(self, query: str, limit: int) -> list[SourceRecord]:
        params: dict[str, str | int] = {
            "search": query,
            "per-page": limit,
            "select": "id,doi,display_name,abstract_inverted_index,primary_location",
        }
        if self._mailto:
            params["mailto"] = self._mailto
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        try:
            response = self._client.get(f"{BASE_URL}/works", params=params, headers=headers)
            response.raise_for_status()
            results = response.json()["results"]
        except (httpx.HTTPError, KeyError, ValueError) as error:
            raise SourceError(f"openalex: {type(error).__name__}: {error}") from error
        return [record for work in results if (record := _record(work)) is not None]


def _record(work: dict[str, Any]) -> SourceRecord | None:
    abstract = rebuild_abstract(work.get("abstract_inverted_index"))
    if not abstract:
        return None  # nothing to compare
    doi = doi_ref(work.get("doi"))
    landing = (work.get("primary_location") or {}).get("landing_page_url")
    return SourceRecord(
        source_type=SourceType.OPENALEX,
        ref=doi or str(work.get("id", "")),
        title=work.get("display_name"),
        url=f"https://doi.org/{doi}" if doi else landing or work.get("id"),
        abstract=abstract,
    )


def rebuild_abstract(index: dict[str, list[int]] | None) -> str:
    """{'Teachers': [0], 'reported': [1]} -> 'Teachers reported'."""
    if not index:
        return ""
    positions = {position: word for word, places in index.items() for position in places}
    return clean_text(" ".join(positions[i] for i in sorted(positions)))

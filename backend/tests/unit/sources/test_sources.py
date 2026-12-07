import json
from datetime import UTC, datetime, timedelta

import httpx2 as httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.domain.enums import SourceType
from app.models import Base
from app.sources.base import SourceError, SourceRecord, clean_text, doi_ref
from app.sources.core import Core
from app.sources.crossref import Crossref
from app.sources.openalex import OpenAlex, rebuild_abstract
from app.sources.search import cache_key, search_sources

NOW = datetime(2026, 12, 7, 12, tzinfo=UTC)
WORK = {
    "id": "https://openalex.org/W1",
    "doi": "https://doi.org/10.1234/ABC",
    "display_name": "Class size and pupil performance",
    "abstract_inverted_index": {"Larger": [0], "classes": [1], "lowered": [2], "scores.": [3]},
    "primary_location": {"landing_page_url": "https://journal.example/1"},
}


def mock(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_text_helpers() -> None:
    assert rebuild_abstract({"b": [1], "a": [0, 2]}) == "a b a"
    assert rebuild_abstract(None) == ""
    assert doi_ref("https://doi.org/10.1/AbC") == "10.1/abc"
    assert clean_text("<jats:p>Walimu &amp; wanafunzi</jats:p>\n\n") == "Walimu & wanafunzi"


def test_openalex_request_and_record() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["params"] = dict(request.url.params)
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(
            200, json={"results": [WORK, {**WORK, "abstract_inverted_index": None}]}
        )

    [record] = OpenAlex(mock(handler), api_key="k1", mailto="team@example.org").search("q", 5)
    assert seen["params"]["search"] == "q"
    assert seen["params"]["per-page"] == "5"
    assert seen["params"]["mailto"] == "team@example.org"
    assert seen["auth"] == "Bearer k1"
    assert record == SourceRecord(
        SourceType.OPENALEX,
        "10.1234/abc",
        "Class size and pupil performance",
        "https://doi.org/10.1234/abc",
        "Larger classes lowered scores.",
    )

    OpenAlex(mock(handler)).search("q", 5)  # no key, no mailto: still works
    assert "mailto" not in seen["params"]
    assert seen["auth"] is None


def test_rate_limit_is_a_source_error() -> None:
    limited = mock(lambda _r: httpx.Response(429, json={"error": "Rate limit exceeded"}))
    with pytest.raises(SourceError):
        OpenAlex(limited).search("q", 5)


def test_crossref_and_core_records() -> None:
    crossref = mock(
        lambda _r: httpx.Response(
            200,
            json={
                "message": {
                    "items": [
                        {
                            "DOI": "10.5/X",
                            "title": ["Ufaulu wa wanafunzi"],
                            "abstract": "<jats:p>Abstract text here.</jats:p>",
                            "URL": "https://doi.org/10.5/x",
                        },
                        {"DOI": "10.5/Y", "title": ["No abstract"]},
                    ]
                }
            },
        )
    )
    [record] = Crossref(crossref).search("q", 5)
    assert (record.ref, record.title, record.abstract) == (
        "10.5/x",
        "Ufaulu wa wanafunzi",
        "Abstract text here.",
    )

    core_work = {
        "id": 77,
        "doi": None,
        "title": "Open paper",
        "abstract": "Short abstract.",
        "fullText": "Not available for public API users.",
        "downloadUrl": "https://core.ac.uk/download/77.pdf",
    }
    core = mock(lambda _r: httpx.Response(200, json={"results": [core_work]}))
    [record] = Core(core).search("q", 5)
    assert record.full_text == ""  # the placeholder is not text
    assert record.text == "Short abstract."
    assert record.ref == "https://core.ac.uk/download/77.pdf"  # no DOI: the URL

    full = mock(
        lambda _r: httpx.Response(200, json={"results": [{**core_work, "fullText": "Full."}]})
    )
    assert Core(full, api_key="k").search("q", 5)[0].text == "Full."


class Counting:
    """A fake source: answers from `answers` (query -> records) and counts calls."""

    def __init__(self, source_type, answers=None, *, fail=False) -> None:
        self.source_type = source_type
        self.answers = answers or {}
        self.fail = fail
        self.calls = 0

    def search(self, query, limit):
        self.calls += 1
        if self.fail:
            raise SourceError("down")
        return self.answers.get(query, [])[:limit]


def record(ref, text, source_type=SourceType.OPENALEX):
    return SourceRecord(source_type, ref, f"Title {ref}", f"https://doi.org/{ref}", text)


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def test_search_caches_dedupes_and_skips_failing_sources(session) -> None:
    openalex = Counting(SourceType.OPENALEX, {"q1": [record("10.1/a", "short")]})
    crossref = Counting(
        SourceType.CROSSREF,
        {"q1": [record("10.1/A", "a longer text", SourceType.CROSSREF), record("10.1/b", "b")]},
    )
    core = Counting(SourceType.CORE, fail=True)

    def run(now=NOW):
        return search_sources(
            session,
            [openalex, crossref, core],
            ["q1", "q2"],
            per_query=5,
            max_records=10,
            cache_days=30,
            now=now,
        )

    found = run()
    assert sorted(r.ref for r in found.records) == ["10.1/A", "10.1/b"]  # one 10.1/a: longest
    assert core.calls == 1  # failed once, not asked again for q2
    assert found.status["core"].error == "down"
    assert found.status["openalex"].searched == 2

    again = run()  # same queries: answered from the cache
    assert openalex.calls == 2
    assert again.status["openalex"].from_cache == 2
    assert sorted(r.ref for r in again.records) == sorted(r.ref for r in found.records)

    run(NOW + timedelta(days=31))  # expired: fetched again
    assert openalex.calls == 4
    assert cache_key("openalex", " Q1 ", 5) == cache_key("openalex", "q1", 5)


def test_record_limit_is_shared_round_robin(session) -> None:
    many = {q: [record(f"10.{q}/{i}", "x") for i in range(5)] for q in ("q1", "q2")}
    source = Counting(SourceType.OPENALEX, many)
    found = search_sources(
        session, [source], ["q1", "q2"], per_query=5, max_records=4, cache_days=30, now=NOW
    )
    assert [r.ref for r in found.records] == ["10.q1/0", "10.q2/0", "10.q1/1", "10.q2/1"]
    assert json.dumps([r.to_json() for r in found.records])  # cache-serialisable

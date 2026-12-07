"""External sources in the analysis job, with fake sources, a fake LLM and a fake model."""

import uuid

from app.domain.enums import SourceType
from app.models.analysis import Analysis
from app.sources.base import SourceError, SourceRecord
from app.workers.analysis import run_analysis
from tests.unit.api.corpus import OWN_TEXT, ingest, thesis
from tests.unit.api.test_semantic_analysis import SAME_MEANING, SOURCE_EN, TRANSLATED_SW
from tests.unit.fakes import FakeEmbedder, FakeLLM

LECTURER = "mhadhiri@example.ac.tz"
COPIED = "Maize yields fell by almost forty percent in villages that lacked irrigation schemes."
WORK = SourceRecord(
    SourceType.OPENALEX,
    "10.4321/kilimo.2020",
    "Smallholder farming in Tanzania",
    "https://doi.org/10.4321/kilimo.2020",
    f"{' '.join(SOURCE_EN)} {COPIED}",
)
VERDICT = {"explanation": "Same findings.", "verdict": "plagiarism", "confidence": 0.8}


class FakeSource:
    def __init__(self, records=(), *, fail=False, source_type=SourceType.OPENALEX) -> None:
        self.source_type = source_type
        self.records = list(records)
        self.fail = fail
        self.queries: list[str] = []

    def search(self, query, limit):
        self.queries.append(query)
        if self.fail:
            raise SourceError("rate limited")
        return self.records[:limit]


def answer(system: str, _user: str) -> dict:
    if "search queries" in system:
        return {"queries": ["smallholder maize farmers improved seeds", "extension officers"]}
    return VERDICT


def analyse(client, make_user, login, db, settings, sources, llm, external=None):
    make_user(LECTURER)
    headers = login(LECTURER)
    paragraphs = [f"{OWN_TEXT[0]} {' '.join(TRANSLATED_SW)}", f"{OWN_TEXT[1]} {COPIED}"]
    document = client.post(
        "/documents",
        files={"file": ("mpya.docx", thesis(paragraphs))},
        data={"title": "Kilimo cha mahindi kwa wakulima wadogo"},
        headers=headers,
    ).json()
    ingest(db, settings, document["id"])
    started = client.post(f"/documents/{document['id']}/analyses", headers=headers).json()
    with db() as session:
        if external is not None:  # change the frozen settings, as an admin's .env would
            analysis = session.get_one(Analysis, uuid.UUID(started["id"]))
            snapshot = analysis.config_snapshot
            analysis.config_snapshot = {
                **snapshot,
                "external": {**snapshot["external"], **external},
            }
            session.commit()
        run_analysis(
            session,
            uuid.UUID(started["id"]),
            lambda: FakeEmbedder(SAME_MEANING),
            lambda: llm,
            lambda: sources,
        )
    analysis = client.get(f"/analyses/{started['id']}", headers=headers).json()
    found = client.get(f"/analyses/{started['id']}/matches", headers=headers).json()["items"]
    return analysis, found


def test_external_works_give_matches_with_links(client, make_user, login, db, api_settings) -> None:
    llm = FakeLLM(answer, provider=api_settings.llm_provider, model=api_settings.llm_model)
    openalex, crossref = FakeSource([WORK]), FakeSource(source_type=SourceType.CROSSREF)
    analysis, found = analyse(client, make_user, login, db, api_settings, [openalex, crossref], llm)

    assert analysis["status"] == "completed", analysis["error"]
    by_type = {m["match_type"]: m for m in found}
    assert set(by_type) == {"translation", "exact"}
    for match in found:
        assert match["source_type"] == "openalex"
        assert match["source_ref"] == "10.4321/kilimo.2020"
        assert match["source_title"] == "Smallholder farming in Tanzania"
    assert by_type["translation"]["source_text"] == " ".join(SOURCE_EN[:2])
    assert by_type["translation"]["verdict"] == "plagiarism"  # verified by the LLM
    assert by_type["exact"]["verdict"] == "unverified"  # exact copies are not sent
    assert COPIED.rstrip(".") in by_type["exact"]["source_text"]

    assert openalex.queries == ["smallholder maize farmers improved seeds", "extension officers"]
    query_calls = [user for system, user in llm.calls if "search queries" in system]
    assert query_calls  # one call per passage, each with that passage only
    assert all(OWN_TEXT[2] not in user for user in query_calls)

    report = analysis["config_snapshot"]["external_result"]
    assert report["status"] == "completed"
    assert report["queries_from"] == "llm"
    assert report["sources"]["openalex"]["records"] == 1
    assert analysis["config_snapshot"]["external"]["openalex_api_key"] is False


def test_failing_sources_and_llm_never_fail_the_analysis(
    client, make_user, login, db, api_settings
) -> None:
    down = FakeLLM(fail=True, provider=api_settings.llm_provider, model=api_settings.llm_model)
    sources = [FakeSource(fail=True), FakeSource(fail=True, source_type=SourceType.CORE)]
    analysis, found = analyse(client, make_user, login, db, api_settings, sources, down)
    assert analysis["status"] == "completed"
    assert found == []
    report = analysis["config_snapshot"]["external_result"]
    assert report["queries_from"] == "title"  # no LLM: the document title is the query
    assert sources[0].queries == ["Kilimo cha mahindi kwa wakulima wadogo"]
    assert report["sources"]["openalex"]["error"] == "rate limited"
    assert report["sources"]["core"]["error"] == "rate limited"


def test_external_sources_can_be_switched_off(client, make_user, login, db, api_settings) -> None:
    source = FakeSource([WORK])
    llm = FakeLLM(answer, provider=api_settings.llm_provider, model=api_settings.llm_model)
    analysis, found = analyse(
        client, make_user, login, db, api_settings, [source], llm, external={"enabled": False}
    )
    assert analysis["status"] == "completed"
    assert source.queries == []
    assert found == []
    assert analysis["config_snapshot"]["external_result"] == {"status": "disabled"}

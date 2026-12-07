"""Paraphrase and translation detection through the API, with a fake embedding model."""

import uuid

from sqlalchemy import func, select

from app.models.embedding import SentenceEmbedding
from app.workers.analysis import run_analysis
from tests.unit.api.corpus import OWN_TEXT, ingest, thesis
from tests.unit.fakes import FakeEmbedder, FakeLLM

ADMIN = "admin@example.ac.tz"
LECTURER = "mhadhiri@example.ac.tz"

SOURCE_EN = [
    "The study found that most smallholder farmers could not afford improved seeds.",
    "Extension officers visited the villages only twice during the whole growing season.",
    "Farmers who joined cooperatives obtained better prices for their maize.",
]
TRANSLATED_SW = [
    "Utafiti uligundua kuwa wakulima wengi wadogo hawakuweza kumudu mbegu bora.",
    "Maafisa ugani walitembelea vijiji mara mbili tu katika msimu mzima wa kilimo.",
]
PARAPHRASED_EN = "Maize growers in cooperatives were able to sell their harvest at higher prices."
SAME_MEANING = [
    [SOURCE_EN[0], TRANSLATED_SW[0]],
    [SOURCE_EN[1], TRANSLATED_SW[1]],
    [SOURCE_EN[2], PARAPHRASED_EN],
]


def setup(client, make_user, login, db, settings, fake, suspect_paragraphs):
    make_user(ADMIN, role="admin")
    make_user(LECTURER)
    source = client.post(
        "/repository/documents",
        files={"file": ("chanzo.docx", thesis([" ".join(SOURCE_EN)]))},
        headers=login(ADMIN),
    ).json()
    ingest(db, settings, source["id"], fake)
    headers = login(LECTURER)
    submission = client.post(
        "/documents", files={"file": ("mpya.docx", thesis(suspect_paragraphs))}, headers=headers
    ).json()
    ingest(db, settings, submission["id"], fake)
    started = client.post(f"/documents/{submission['id']}/analyses", headers=headers).json()
    with db() as session:
        run_analysis(session, uuid.UUID(started["id"]), lambda: fake)
    return source, submission, started, headers


def test_translated_sentences_become_one_passage(
    client, make_user, login, db, api_settings
) -> None:
    fake = FakeEmbedder(SAME_MEANING)
    own = OWN_TEXT[0]
    source, submission, started, headers = setup(
        client, make_user, login, db, api_settings, fake, [f"{own} {' '.join(TRANSLATED_SW)}"]
    )
    analysis = client.get(f"/analyses/{started['id']}", headers=headers).json()
    assert analysis["status"] == "completed", analysis["error"]
    semantic = analysis["config_snapshot"]["semantic"]
    assert semantic["embedding_model"] == "test-embedding-model"
    assert semantic["embedding_revision"] == "fake-revision-1"
    assert semantic["unit"] == "sentence"
    assert analysis["config_snapshot"]["repository_documents_semantic"] == 1

    [match] = client.get(f"/analyses/{started['id']}/matches", headers=headers).json()["items"]
    text = client.get(f"/documents/{submission['id']}/text", headers=headers).json()["text"]
    assert match["match_type"] == "translation"
    assert match["source_ref"] == source["id"]
    assert text[match["start_char"] : match["end_char"]] == " ".join(TRANSLATED_SW)
    assert match["source_text"] == " ".join(SOURCE_EN[:2])
    assert 0.7 <= match["similarity"] <= 1
    assert match["verdict"] == "unverified"


def test_paraphrase_in_the_same_language(client, make_user, login, db, api_settings) -> None:
    fake = FakeEmbedder(SAME_MEANING)
    _, _, started, headers = setup(
        client,
        make_user,
        login,
        db,
        api_settings,
        fake,
        ["Data were collected from two hundred households in the district.", PARAPHRASED_EN],
    )
    found = client.get(f"/analyses/{started['id']}/matches", headers=headers).json()["items"]
    assert [(m["match_type"], m["source_text"]) for m in found] == [("paraphrase", SOURCE_EN[2])]


def test_unrelated_text_gives_no_semantic_matches(
    client, make_user, login, db, api_settings
) -> None:
    fake = FakeEmbedder(SAME_MEANING)
    _, _, started, headers = setup(client, make_user, login, db, api_settings, fake, OWN_TEXT)
    assert client.get(f"/analyses/{started['id']}/matches", headers=headers).json()["total"] == 0


def test_repository_membership_drives_the_semantic_index(
    client, make_user, login, db, api_settings, queued_embeddings
) -> None:
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)
    document = client.post(
        "/documents", files={"file": ("a.docx", thesis(SOURCE_EN))}, headers=admin
    ).json()
    ingest(db, api_settings, document["id"])

    def rows() -> int:
        with db() as session:
            return session.scalar(select(func.count()).select_from(SentenceEmbedding)) or 0

    assert rows() == 0  # plain uploads are never embedded into the index
    client.post(f"/repository/documents/{document['id']}", headers=admin)
    assert queued_embeddings == [uuid.UUID(document["id"])]
    ingest(db, api_settings, document["id"])  # re-ingesting embeds a repository document
    assert rows() == len(SOURCE_EN)
    client.delete(f"/repository/documents/{document['id']}", headers=admin)
    assert rows() == 0


def llm_for(settings, **kwargs) -> FakeLLM:
    """A fake LLM under the provider and model the analysis snapshot expects."""
    return FakeLLM(provider=settings.llm_provider, model=settings.llm_model, **kwargs)


def run_with(client, make_user, login, db, settings, llm, paragraphs):
    fake = FakeEmbedder(SAME_MEANING)
    _, _, started, headers = setup(client, make_user, login, db, settings, fake, paragraphs)
    with db() as session:  # run again, now with the LLM
        run_analysis(session, uuid.UUID(started["id"]), lambda: fake, lambda: llm)
    analysis = client.get(f"/analyses/{started['id']}", headers=headers).json()
    found = client.get(f"/analyses/{started['id']}/matches", headers=headers).json()["items"]
    return analysis, found


VERDICT = {
    "explanation": "Both passages report the same findings in different languages.",
    "verdict": "plagiarism",
    "confidence": 0.86,
}


def test_semantic_passages_get_llm_verdicts(client, make_user, login, db, api_settings) -> None:
    llm = llm_for(api_settings, respond=lambda _s, _u: VERDICT)
    analysis, [match] = run_with(
        client, make_user, login, db, api_settings, llm, [" ".join(TRANSLATED_SW)]
    )
    assert analysis["status"] == "completed"
    assert match["verdict"] == "plagiarism"
    assert match["confidence"] == 0.86
    assert match["explanation"] == VERDICT["explanation"]
    [(_, sent)] = llm.calls  # one merged passage, one call
    assert TRANSLATED_SW[0] in sent
    assert SOURCE_EN[0] in sent
    assert "Data were collected" not in sent  # nothing outside the two passages
    snapshot = analysis["config_snapshot"]
    assert snapshot["verification"]["prompt_version"] == "verify_v1"
    assert snapshot["verification_result"] == {
        "status": "completed",
        "verified": 1,
        "attempted": 1,
        "invalid_output": 0,
    }


def test_false_match_verdict_is_kept(client, make_user, login, db, api_settings) -> None:
    llm = llm_for(api_settings, respond=lambda _s, _u: {**VERDICT, "verdict": "false_match"})
    _, [match] = run_with(client, make_user, login, db, api_settings, llm, [PARAPHRASED_EN])
    assert match["verdict"] == "false_match"  # the report (Phase 5) leaves these out


def test_unavailable_llm_never_fails_the_analysis(
    client, make_user, login, db, api_settings
) -> None:
    analysis, [match] = run_with(
        client,
        make_user,
        login,
        db,
        api_settings,
        llm_for(api_settings, fail=True),
        [PARAPHRASED_EN],
    )
    assert analysis["status"] == "completed"
    assert match["verdict"] == "unverified"
    assert analysis["config_snapshot"]["verification_result"]["status"] == "unavailable"

    other_model = FakeLLM(respond=lambda _s, _u: VERDICT)  # not the model in the snapshot
    with db() as session:
        run_analysis(
            session,
            uuid.UUID(analysis["id"]),
            lambda: FakeEmbedder(SAME_MEANING),
            lambda: other_model,
        )
    headers = login(LECTURER)
    [match] = client.get(f"/analyses/{analysis['id']}/matches", headers=headers).json()["items"]
    assert match["verdict"] == "unverified"
    assert other_model.calls == []


def test_invalid_output_leaves_the_match_unverified(
    client, make_user, login, db, api_settings
) -> None:
    llm = llm_for(api_settings, respond=lambda _s, _u: "I think it is plagiarism.")
    analysis, [match] = run_with(client, make_user, login, db, api_settings, llm, [PARAPHRASED_EN])
    assert match["verdict"] == "unverified"
    assert len(llm.calls) == 2  # one retry
    assert analysis["config_snapshot"]["verification_result"]["status"] == "partial"

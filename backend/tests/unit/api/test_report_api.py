"""Report, match exclusion and source exclusion (Phase 5) through the API."""

import uuid

from app.domain.enums import Verdict
from app.models.activity import ActivityEvent
from app.models.match import Match
from app.schemas.report import REPORT_DISCLAIMER
from tests.unit.api.corpus import COPIED, OWN_TEXT, REFERENCE
from tests.unit.api.test_analyses_api import (
    ADMIN,
    LECTURER,
    add_repository_document,
    analyse,
    submit,
)

OTHER = "mwingine@example.ac.tz"


def copied_analysis(client, make_user, login, db, settings) -> tuple[dict, dict, str]:
    """A completed analysis whose document copies one passage from a repository thesis."""
    make_user(ADMIN, role="admin")
    make_user(LECTURER)
    source_id = add_repository_document(client, login(ADMIN), db, settings)
    headers = login(LECTURER)
    document_id = submit(client, headers, db, settings, [OWN_TEXT[0], COPIED, OWN_TEXT[1]])
    return analyse(client, headers, db, document_id), headers, source_id


def report(client, headers, analysis_id: str) -> dict:
    response = client.get(f"/analyses/{analysis_id}/report", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_report_scores_the_copied_passage(client, make_user, login, db, api_settings) -> None:
    analysis, headers, source_id = copied_analysis(client, make_user, login, db, api_settings)
    result = report(client, headers, analysis["id"])

    assert result["disclaimer"] == REPORT_DISCLAIMER
    assert 0 < result["matched_words"] < result["total_words"]
    assert result["similarity_percent"] == round(
        100 * result["matched_words"] / result["total_words"], 2
    )
    assert [s["source_ref"] for s in result["by_source"]] == [source_id]
    assert result["by_source"][0]["source_title"] == "Tasnifu ya Zamani"
    assert result["by_type"]["exact"] == result["similarity_percent"]
    assert {m["match_type"] for m in result["matches"]} == {"exact"}


def test_references_are_not_counted(client, make_user, login, db, api_settings) -> None:
    analysis, headers, _ = copied_analysis(client, make_user, login, db, api_settings)
    text = client.get(f"/documents/{analysis['document_id']}/text", headers=headers).json()["text"]
    body_words = len(text.split()) - len(REFERENCE.split())
    assert report(client, headers, analysis["id"])["total_words"] <= body_words


def test_excluding_a_match_removes_it_from_the_score_and_back(
    client, make_user, login, db, api_settings
) -> None:
    analysis, headers, _ = copied_analysis(client, make_user, login, db, api_settings)
    match_id = report(client, headers, analysis["id"])["matches"][0]["id"]
    url = f"/analyses/{analysis['id']}/matches/{match_id}"

    excluded = client.patch(url, json={"excluded_by_user": True}, headers=headers)
    assert excluded.status_code == 200, excluded.text
    assert excluded.json()["excluded_by_user"] is True
    after = report(client, headers, analysis["id"])
    assert after["similarity_percent"] == 0
    assert after["matches"] == []

    client.patch(url, json={"excluded_by_user": False}, headers=headers)
    assert report(client, headers, analysis["id"])["similarity_percent"] > 0


def test_excluding_a_source_recomputes_and_can_be_undone(
    client, make_user, login, db, api_settings
) -> None:
    analysis, headers, source_id = copied_analysis(client, make_user, login, db, api_settings)
    url = f"/analyses/{analysis['id']}/exclude-source"
    body = {"source_type": "repository", "source_ref": source_id}

    excluded = client.post(url, json=body, headers=headers)
    assert excluded.status_code == 200, excluded.text
    assert excluded.json()["similarity_percent"] == 0
    assert excluded.json()["by_source"] == []

    restored = client.post(url, json={**body, "excluded": False}, headers=headers).json()
    assert restored["by_source"][0]["source_ref"] == source_id

    # The activity log names the source by its title, not only by its id.
    with db() as session:
        events = session.query(ActivityEvent).filter_by(target_id=uuid.UUID(analysis["id"])).all()
    titles = {e.details.get("source_title") for e in events if "source_ref" in e.details}
    assert titles == {"Tasnifu ya Zamani"}

    unknown = client.post(url, json={**body, "source_ref": "10.1/none"}, headers=headers)
    assert unknown.status_code == 404


def test_set_aside_verdicts_do_not_count(client, make_user, login, db, api_settings) -> None:
    analysis, headers, _ = copied_analysis(client, make_user, login, db, api_settings)
    with db() as session:
        for match in session.query(Match).filter_by(analysis_id=uuid.UUID(analysis["id"])):
            match.verdict = Verdict.PROPERLY_CITED
        session.commit()
    assert report(client, headers, analysis["id"])["similarity_percent"] == 0
    # Still listed for the reviewer, just not scored.
    assert client.get(f"/analyses/{analysis['id']}/matches", headers=headers).json()["total"]


def test_report_rules(client, make_user, login, db, api_settings, queued_analyses) -> None:
    analysis, headers, _ = copied_analysis(client, make_user, login, db, api_settings)
    make_user(OTHER)
    other = login(OTHER)
    # Other lecturers cannot see or change it (404, so ids do not leak).
    assert client.get(f"/analyses/{analysis['id']}/report", headers=other).status_code == 404
    match_id = report(client, headers, analysis["id"])["matches"][0]["id"]
    patch = client.patch(
        f"/analyses/{analysis['id']}/matches/{match_id}",
        json={"excluded_by_user": True},
        headers=other,
    )
    assert patch.status_code == 404
    # A match id from no analysis of this one.
    missing = client.patch(
        f"/analyses/{analysis['id']}/matches/{uuid.uuid4()}",
        json={"excluded_by_user": True},
        headers=headers,
    )
    assert missing.status_code == 404
    # Not completed yet: 409.
    queued = client.post(f"/documents/{analysis['document_id']}/analyses", headers=headers).json()
    response = client.get(f"/analyses/{queued['id']}/report", headers=headers)
    assert response.status_code == 409
    assert response.json()["detail"] == "Results are not available (status: queued)"


def test_pdf_export(client, make_user, login, db, api_settings) -> None:
    analysis, headers, _ = copied_analysis(client, make_user, login, db, api_settings)
    response = client.get(f"/analyses/{analysis['id']}/report.pdf", headers=headers)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == (
        'attachment; filename="similarity-report-mpya.pdf"'
    )
    assert response.content.startswith(b"%PDF")

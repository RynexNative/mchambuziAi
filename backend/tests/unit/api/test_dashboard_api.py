"""GET /dashboard: a person's own work, never anyone else's."""

from tests.unit.api.corpus import OWN_TEXT
from tests.unit.api.test_analyses_api import ADMIN, LECTURER, submit
from tests.unit.api.test_report_api import OTHER, copied_analysis, report


def dashboard(client, headers) -> dict:
    response = client.get("/dashboard", params={"months": 3}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_dashboard_shows_my_reports_running_and_unchecked_work(
    client, make_user, login, db, api_settings
) -> None:
    analysis, headers, _ = copied_analysis(client, make_user, login, db, api_settings)
    waiting = submit(client, headers, db, api_settings, [OWN_TEXT[0]])
    running_doc = submit(client, headers, db, api_settings, [OWN_TEXT[1]])
    started = client.post(f"/documents/{running_doc}/analyses", headers=headers)
    assert started.status_code == 201, started.text

    result = dashboard(client, headers)

    assert result["totals"] == {"documents": 3, "analyses": 2, "in_progress": 1, "not_analysed": 1}
    [done] = result["recent"]
    assert done["analysis_id"] == analysis["id"]
    assert done["status"] == "completed"
    assert (
        done["similarity_percent"] == report(client, headers, analysis["id"])["similarity_percent"]
    )
    assert done["similarity_percent"] > 0
    [queued] = result["in_progress"]
    assert queued["document_id"] == running_doc
    assert queued["status"] == "queued"
    assert queued["similarity_percent"] is None
    assert [d["document_id"] for d in result["not_analysed"]] == [waiting]
    assert len(result["months"]) == 3
    this_month = result["months"][-1]
    assert (this_month["documents"], this_month["analyses"]) == (3, 2)


def test_dashboard_counts_only_my_own_uploads(client, make_user, login, db, api_settings) -> None:
    copied_analysis(client, make_user, login, db, api_settings)  # the lecturer's work
    make_user(OTHER)

    other = dashboard(client, login(OTHER))
    assert other["totals"] == {"documents": 0, "analyses": 0, "in_progress": 0, "not_analysed": 0}
    assert other["recent"] == other["in_progress"] == other["not_analysed"] == []

    # The admin sees the lecturer's documents elsewhere, but their own dashboard is their own
    # work, and the thesis they put straight into the repository is not a check.
    admin = dashboard(client, login(ADMIN))
    assert admin["totals"]["documents"] == 0


def test_platform_admins_have_no_dashboard(client, make_user, login) -> None:
    make_user("root@mchambuzi.example", role="platform_admin", institution=None)
    response = client.get("/dashboard", headers=login("root@mchambuzi.example"))
    assert response.status_code == 403
    make_user(LECTURER)
    assert client.get("/dashboard").status_code == 401

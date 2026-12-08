"""Audit log, usage statistics and the platform admin's view of institutions."""

from datetime import UTC, datetime

from app.activity.stats import count_by_month, last_months
from app.domain.enums import UserRole
from tests.unit.api.test_documents_api import make_pdf
from tests.unit.api.test_documents_api import upload as post_upload

PDF = make_pdf([["Utafiti huu unachunguza kilimo cha mahindi katika mkoa wa Dodoma."]])


def upload(client, headers, **form) -> None:
    response = post_upload(client, headers, PDF, **form)
    assert response.status_code == 201, response.text


def actions(page: dict) -> list[str]:
    return [item["action"] for item in page["items"]]


def test_last_months_cross_the_year() -> None:
    now = datetime(2026, 2, 10, tzinfo=UTC)
    assert last_months(now, 4) == ["2025-11", "2025-12", "2026-01", "2026-02"]
    moments = [datetime(2025, 12, 1, tzinfo=UTC), datetime(2024, 1, 1, tzinfo=UTC)]
    assert count_by_month(moments, last_months(now, 4)) == {"2025-12": 1}


def test_admin_sees_the_institutions_actions(client, make_user, login) -> None:
    make_user("admin@udsm.ac.tz", role=UserRole.ADMIN, institution="UDSM")
    lecturer = make_user("a@udsm.ac.tz", institution="UDSM")
    make_user("b@udom.ac.tz", institution="UDOM")
    login("b@udom.ac.tz")  # another institution: never visible
    headers = login("a@udsm.ac.tz")
    upload(client, headers, title="Tasnifu ya majaribio")
    admin = login("admin@udsm.ac.tz")

    page = client.get("/activity", headers=admin).json()
    # SQLite keeps whole seconds, so events of the same second have no fixed order here.
    assert sorted(actions(page)) == ["document_uploaded", "login", "login"]
    uploaded = next(i for i in page["items"] if i["action"] == "document_uploaded")
    assert uploaded["actor_email"] == "a@udsm.ac.tz"
    assert uploaded["details"] == {"title": "Tasnifu ya majaribio"}

    mine = client.get("/activity", params={"user_id": str(lecturer.id)}, headers=admin).json()
    assert sorted(actions(mine)) == ["document_uploaded", "login"]
    only = client.get("/activity", params={"action": "login"}, headers=admin).json()
    assert only["total"] == 2


def test_failed_logins_are_recorded_for_known_accounts(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    make_user("mhadhiri@example.ac.tz")
    client.post("/auth/login", json={"email": "mhadhiri@example.ac.tz", "password": "x"})
    client.post("/auth/login", json={"email": "hayupo@example.ac.tz", "password": "x"})
    page = client.get(
        "/activity", params={"action": "login_failed"}, headers=login("admin@example.ac.tz")
    ).json()
    assert page["total"] == 1
    assert page["items"][0]["actor_email"] == "mhadhiri@example.ac.tz"


def test_platform_admin_sees_account_events_only(client, make_user, login) -> None:
    make_user("root@mchambuzi.example", role=UserRole.PLATFORM_ADMIN, institution=None)
    make_user("mhadhiri@example.ac.tz")
    upload(client, login("mhadhiri@example.ac.tz"))
    page = client.get("/activity", headers=login("root@mchambuzi.example")).json()
    assert "document_uploaded" not in actions(page)
    assert "login" in actions(page)


def test_lecturers_cannot_read_the_log(client, make_user, login) -> None:
    make_user("mhadhiri@example.ac.tz")
    headers = login("mhadhiri@example.ac.tz")
    assert client.get("/activity", headers=headers).status_code == 403
    assert client.get("/stats", headers=headers).status_code == 403


def test_stats_count_each_persons_work(client, make_user, login) -> None:
    make_user("admin@udsm.ac.tz", role=UserRole.ADMIN, institution="UDSM")
    make_user("a@udsm.ac.tz", institution="UDSM")
    make_user("b@udom.ac.tz", institution="UDOM")
    busy = login("a@udsm.ac.tz")
    upload(client, busy)
    upload(client, busy)
    upload(client, login("b@udom.ac.tz"))

    stats = client.get("/stats", params={"months": 3}, headers=login("admin@udsm.ac.tz")).json()
    assert stats["totals"]["users"] == 2
    assert stats["totals"]["documents"] == 2  # UDOM's upload is not counted
    assert stats["users"][0]["email"] == "a@udsm.ac.tz"
    assert stats["users"][0]["documents"] == 2
    assert len(stats["months"]) == 3
    assert stats["months"][-1]["documents"] == 2


def test_admin_filters_documents_by_person(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    a = make_user("a@example.ac.tz")
    make_user("b@example.ac.tz")
    upload(client, login("a@example.ac.tz"))
    upload(client, login("b@example.ac.tz"))
    admin = login("admin@example.ac.tz")
    assert len(client.get("/documents", headers=admin).json()) == 2
    only_a = client.get("/documents", params={"uploaded_by": str(a.id)}, headers=admin).json()
    assert [d["uploaded_by"] for d in only_a] == [str(a.id)]


def test_platform_admin_creates_and_lists_institutions(client, make_user, login) -> None:
    make_user("root@mchambuzi.example", role=UserRole.PLATFORM_ADMIN, institution=None)
    platform = login("root@mchambuzi.example")
    body = {
        "name": "  Chuo Kikuu   cha Mzumbe ",
        "admin_email": "admin@mzumbe.ac.tz",
        "admin_password": "nenosiri-la-admin",
        "admin_full_name": "Bi. Neema",
    }
    created = client.post("/platform/institutions", json=body, headers=platform)
    assert created.status_code == 201, created.text
    assert created.json()["institution"]["name"] == "Chuo Kikuu cha Mzumbe"
    assert created.json()["admin"]["role"] == "admin"
    assert client.post("/platform/institutions", json=body, headers=platform).status_code == 409

    login_admin = client.post(
        "/auth/login", json={"email": "admin@mzumbe.ac.tz", "password": "nenosiri-la-admin"}
    )
    assert login_admin.status_code == 200
    listed = client.get("/platform/institutions", headers=platform).json()
    assert listed[0]["users"] == 1
    assert listed[0]["last_activity_at"] is not None


def test_platform_admin_sees_no_documents(client, make_user, login) -> None:
    make_user("root@mchambuzi.example", role=UserRole.PLATFORM_ADMIN, institution=None)
    make_user("mhadhiri@example.ac.tz")
    upload(client, login("mhadhiri@example.ac.tz"))
    platform = login("root@mchambuzi.example")
    assert client.get("/documents", headers=platform).status_code == 403
    assert client.get("/stats", headers=platform).status_code == 403


def test_institution_admins_cannot_use_platform_routes(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    admin = login("admin@example.ac.tz")
    assert client.get("/platform/institutions", headers=admin).status_code == 403

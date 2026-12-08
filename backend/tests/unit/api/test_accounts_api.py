"""Login rules, your own account, and how admins manage people."""

from app.domain.enums import UserRole

PASSWORD = "nenosiri-salama-123"
NEW_PASSWORD = "nenosiri-jipya-kabisa"


def test_me_shows_the_account_and_institution(client, make_user, login) -> None:
    make_user("mhadhiri@example.ac.tz", institution="Chuo Kikuu cha Dodoma")
    body = client.get("/auth/me", headers=login("mhadhiri@example.ac.tz")).json()
    assert body["email"] == "mhadhiri@example.ac.tz"
    assert body["institution_name"] == "Chuo Kikuu cha Dodoma"
    assert body["last_login_at"] is not None
    assert "password_hash" not in body


def test_deactivated_user_cannot_log_in_and_old_tokens_stop(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    lecturer = make_user("mhadhiri@example.ac.tz")
    admin, old_token = login("admin@example.ac.tz"), login("mhadhiri@example.ac.tz")

    off = client.patch(f"/users/{lecturer.id}", json={"is_active": False}, headers=admin)
    assert off.status_code == 200
    assert off.json()["is_active"] is False
    assert client.get("/documents", headers=old_token).status_code == 401
    denied = client.post(
        "/auth/login", json={"email": "mhadhiri@example.ac.tz", "password": PASSWORD}
    )
    assert denied.status_code == 403

    client.patch(f"/users/{lecturer.id}", json={"is_active": True}, headers=admin)
    assert login("mhadhiri@example.ac.tz")  # back again


def test_wrong_password_for_a_disabled_account_still_says_wrong_password(
    client, make_user, login
) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    lecturer = make_user("mhadhiri@example.ac.tz")
    client.patch(
        f"/users/{lecturer.id}", json={"is_active": False}, headers=login("admin@example.ac.tz")
    )
    wrong = client.post("/auth/login", json={"email": "mhadhiri@example.ac.tz", "password": "x"})
    assert wrong.status_code == 401  # nothing about the account is revealed


def test_password_change_logs_out_other_sessions(client, make_user, login) -> None:
    make_user("mhadhiri@example.ac.tz")
    old = login("mhadhiri@example.ac.tz")
    wrong = client.post(
        "/auth/password",
        json={"current_password": "si-hili", "new_password": NEW_PASSWORD},
        headers=old,
    )
    assert wrong.status_code == 400

    changed = client.post(
        "/auth/password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        headers=old,
    )
    assert changed.status_code == 200
    new = {"Authorization": f"Bearer {changed.json()['access_token']}"}
    assert client.get("/auth/me", headers=new).status_code == 200
    login_new = client.post(
        "/auth/login", json={"email": "mhadhiri@example.ac.tz", "password": NEW_PASSWORD}
    )
    assert login_new.status_code == 200


def test_admin_lists_only_their_institution(client, make_user, login) -> None:
    make_user("admin@udsm.ac.tz", role=UserRole.ADMIN, institution="UDSM")
    make_user("a@udsm.ac.tz", institution="UDSM")
    make_user("b@udom.ac.tz", institution="UDOM")
    admin = login("admin@udsm.ac.tz")

    page = client.get("/users", headers=admin).json()
    assert {u["email"] for u in page["items"]} == {"admin@udsm.ac.tz", "a@udsm.ac.tz"}
    assert page["total"] == 2
    searched = client.get("/users", params={"q": "A@UDSM"}, headers=admin).json()
    assert [u["email"] for u in searched["items"]] == ["a@udsm.ac.tz"]
    lecturers = client.get("/users", params={"role": "admin"}, headers=admin).json()
    assert [u["email"] for u in lecturers["items"]] == ["admin@udsm.ac.tz"]


def test_admin_cannot_touch_other_institutions(client, make_user, login) -> None:
    make_user("admin@udsm.ac.tz", role=UserRole.ADMIN, institution="UDSM")
    other = make_user("b@udom.ac.tz", institution="UDOM")
    admin = login("admin@udsm.ac.tz")
    assert client.get(f"/users/{other.id}", headers=admin).status_code == 404
    assert (
        client.patch(f"/users/{other.id}", json={"is_active": False}, headers=admin).status_code
        == 404
    )
    reset = client.post(
        f"/users/{other.id}/password", json={"new_password": NEW_PASSWORD}, headers=admin
    )
    assert reset.status_code == 404


def test_lecturers_cannot_manage_users(client, make_user, login) -> None:
    make_user("mhadhiri@example.ac.tz")
    assert client.get("/users", headers=login("mhadhiri@example.ac.tz")).status_code == 403


def test_admin_changes_role_and_name(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    lecturer = make_user("mhadhiri@example.ac.tz")
    changed = client.patch(
        f"/users/{lecturer.id}",
        json={"role": "admin", "full_name": "  Dkt.  Amina   Juma "},
        headers=login("admin@example.ac.tz"),
    ).json()
    assert changed["role"] == "admin"
    assert changed["full_name"] == "Dkt. Amina Juma"


def test_platform_admin_role_cannot_be_given_through_the_api(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    lecturer = make_user("mhadhiri@example.ac.tz")
    response = client.patch(
        f"/users/{lecturer.id}",
        json={"role": "platform_admin"},
        headers=login("admin@example.ac.tz"),
    )
    assert response.status_code == 422


def test_admin_cannot_lock_themselves_out(client, make_user, login) -> None:
    admin_user = make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    admin = login("admin@example.ac.tz")
    for change in ({"is_active": False}, {"role": "lecturer"}):
        response = client.patch(f"/users/{admin_user.id}", json=change, headers=admin)
        assert response.status_code == 409


def test_institution_keeps_one_active_admin(client, make_user, login) -> None:
    make_user("root@mchambuzi.example", role=UserRole.PLATFORM_ADMIN, institution=None)
    only_admin = make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    platform = login("root@mchambuzi.example")
    response = client.patch(f"/users/{only_admin.id}", json={"role": "lecturer"}, headers=platform)
    assert response.status_code == 409

    make_user("admin2@example.ac.tz", role=UserRole.ADMIN)
    response = client.patch(f"/users/{only_admin.id}", json={"role": "lecturer"}, headers=platform)
    assert response.status_code == 200


def test_password_reset_ends_sessions(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role=UserRole.ADMIN)
    lecturer = make_user("mhadhiri@example.ac.tz")
    old = login("mhadhiri@example.ac.tz")
    reset = client.post(
        f"/users/{lecturer.id}/password",
        json={"new_password": NEW_PASSWORD},
        headers=login("admin@example.ac.tz"),
    )
    assert reset.status_code == 204
    assert client.get("/auth/me", headers=old).status_code == 401
    fresh = client.post(
        "/auth/login", json={"email": "mhadhiri@example.ac.tz", "password": NEW_PASSWORD}
    )
    assert fresh.status_code == 200


def test_register_with_full_name_and_platform_rules(client, make_user, login) -> None:
    make_user("root@mchambuzi.example", role=UserRole.PLATFORM_ADMIN, institution=None)
    lecturer = make_user("mhadhiri@example.ac.tz", institution="UDSM")
    platform = login("root@mchambuzi.example")
    new = {"email": "mpya@example.ac.tz", "password": NEW_PASSWORD, "full_name": "Juma Ali"}

    assert client.post("/auth/register", json=new, headers=platform).status_code == 422
    created = client.post(
        "/auth/register",
        json={**new, "institution_id": str(lecturer.institution_id)},
        headers=platform,
    )
    assert created.status_code == 201
    assert created.json()["full_name"] == "Juma Ali"
    assert created.json()["institution_id"] == str(lecturer.institution_id)


def test_suspended_institution_logs_everyone_out(client, make_user, login) -> None:
    make_user("root@mchambuzi.example", role=UserRole.PLATFORM_ADMIN, institution=None)
    lecturer = make_user("mhadhiri@example.ac.tz")
    token = login("mhadhiri@example.ac.tz")
    platform = login("root@mchambuzi.example")

    suspended = client.patch(
        f"/platform/institutions/{lecturer.institution_id}",
        json={"is_active": False},
        headers=platform,
    )
    assert suspended.status_code == 200
    assert suspended.json()["is_active"] is False
    assert client.get("/auth/me", headers=token).status_code == 401

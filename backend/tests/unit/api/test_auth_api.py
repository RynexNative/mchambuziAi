def test_login_success_and_wrong_password(client, make_user) -> None:
    make_user("mhadhiri@example.ac.tz")
    ok = client.post(
        "/auth/login", json={"email": " Mhadhiri@Example.ac.tz ", "password": "nenosiri-salama-123"}
    )
    assert ok.status_code == 200
    assert ok.json()["token_type"] == "bearer"
    wrong = client.post("/auth/login", json={"email": "mhadhiri@example.ac.tz", "password": "x"})
    unknown = client.post("/auth/login", json={"email": "hayupo@example.ac.tz", "password": "x"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # no hint about which emails exist


def test_protected_routes_need_a_valid_token(client) -> None:
    assert client.get("/documents").status_code == 401
    bad = client.get("/documents", headers={"Authorization": "Bearer not-a-token"})
    assert bad.status_code == 401


def test_only_admins_register_users(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role="admin")
    make_user("mhadhiri@example.ac.tz")
    new_user = {"email": "mpya@example.ac.tz", "password": "nenosiri-refu-sana"}

    as_lecturer = client.post(
        "/auth/register", json=new_user, headers=login("mhadhiri@example.ac.tz")
    )
    assert as_lecturer.status_code == 403

    admin = login("admin@example.ac.tz")
    created = client.post("/auth/register", json=new_user, headers=admin)
    assert created.status_code == 201
    body = created.json()
    assert body["role"] == "lecturer"
    assert body["institution_id"] is not None  # inherits the admin's institution
    assert "password" not in str(body)
    assert client.post("/auth/register", json=new_user, headers=admin).status_code == 409


def test_register_validates_input(client, make_user, login) -> None:
    make_user("admin@example.ac.tz", role="admin")
    admin = login("admin@example.ac.tz")
    short = client.post(
        "/auth/register", json={"email": "a@example.ac.tz", "password": "fupi"}, headers=admin
    )
    bad_email = client.post(
        "/auth/register",
        json={"email": "si-barua-pepe", "password": "nenosiri-refu"},
        headers=admin,
    )
    assert short.status_code == bad_email.status_code == 422

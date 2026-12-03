"""Pruebas del flujo de autenticación: registro y login (RF-012, RF-016)."""


def test_register_creates_client_and_returns_token(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Ana Pérez", "email": "ana@example.com", "password": "supersecret1"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["user"]["role"] == "client"
    assert body["access_token"]


def test_register_duplicate_email_returns_409(client):
    payload = {"name": "Ana", "email": "dup@example.com", "password": "supersecret1"}
    client.post("/api/v1/auth/register", json=payload)
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


def test_login_with_wrong_password_returns_401(client):
    client.post(
        "/api/v1/auth/register",
        json={"name": "Ana", "email": "login@example.com", "password": "supersecret1"},
    )
    response = client.post(
        "/api/v1/auth/login", json={"email": "login@example.com", "password": "wrong-pass"}
    )
    assert response.status_code == 401


def test_login_normalizes_email_case(client):
    client.post(
        "/api/v1/auth/register",
        json={"name": "Ana", "email": "case@example.com", "password": "supersecret1"},
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "  CASE@example.com  ", "password": "supersecret1"},
    )

    assert response.status_code == 200


def test_public_registration_rejects_privileged_roles(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Unsafe",
            "email": "unsafe@example.com",
            "password": "supersecret1",
            "account_type": "owner",
        },
    )

    assert response.status_code == 422


def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_change_password_updates_credentials_for_authenticated_user(client):
    registration = client.post(
        "/api/v1/auth/register",
        json={"name": "Ana", "email": "change@example.com", "password": "old-password-1"},
    )
    headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}

    changed = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "old-password-1", "new_password": "new-password-1"},
    )
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "change@example.com", "password": "old-password-1"},
    )
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "change@example.com", "password": "new-password-1"},
    )

    assert changed.status_code == 200
    assert old_login.status_code == 401
    assert new_login.status_code == 200


def test_change_password_rejects_incorrect_current_password(client):
    registration = client.post(
        "/api/v1/auth/register",
        json={"name": "Ana", "email": "wrong-current@example.com", "password": "old-password-1"},
    )
    headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}

    response = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "wrong-password", "new_password": "new-password-1"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "La contraseña actual es incorrecta"

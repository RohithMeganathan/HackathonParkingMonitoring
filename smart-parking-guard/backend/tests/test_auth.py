"""JWT auth endpoints for the mobile app."""

from fastapi.testclient import TestClient


def test_login_success(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@smartparking.guard", "password": "admin123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token"]
    assert body["user"]["email"] == "admin@smartparking.guard"
    assert body["user"]["role"] == "admin"


def test_login_rejects_bad_password(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@smartparking.guard", "password": "wrong"},
    )
    assert response.status_code == 401


def test_me_requires_token(client: TestClient) -> None:
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_token(client: TestClient) -> None:
    token = client.post(
        "/api/auth/login",
        json={"email": "admin@smartparking.guard", "password": "admin123"},
    ).json()["token"]
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "admin@smartparking.guard"


def test_logout(client: TestClient) -> None:
    token = client.post(
        "/api/auth/login",
        json={"email": "admin@smartparking.guard", "password": "admin123"},
    ).json()["token"]
    response = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

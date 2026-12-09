import jwt
from fastapi.testclient import TestClient

from app.core.config import get_settings


def test_register_login_and_read_profile(client: TestClient) -> None:
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "password": "StrongPass123"},
    )
    assert registered.status_code == 201
    assert registered.json()["email"] == "ada@example.com"
    assert "hashed_password" not in registered.json()

    login = client.post(
        "/api/v1/auth/login",
        data={"username": "ada@example.com", "password": "StrongPass123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert login.json()["token_type"] == "bearer"

    profile = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile.status_code == 200
    assert profile.json()["email"] == "ada@example.com"
    assert "hashed_password" not in profile.json()


def test_duplicate_registration_returns_conflict(client: TestClient) -> None:
    payload = {"email": "ada@example.com", "password": "StrongPass123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_invalid_credentials_are_rejected(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "password": "StrongPass123"},
    )
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "ada@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_invalid_and_expired_tokens_are_rejected(client: TestClient) -> None:
    invalid = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-jwt"},
    )
    assert invalid.status_code == 401

    expired_token = jwt.encode(
        {"sub": "1", "exp": 1},
        get_settings().SECRET_KEY,
        algorithm="HS256",
    )
    expired = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired.status_code == 401


def test_password_must_be_at_least_eight_characters(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "password": "short"},
    )
    assert response.status_code == 422

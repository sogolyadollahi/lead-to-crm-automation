import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "StrongPass123"},
    )
    assert response.status_code == 201
    token = client.post(
        "/api/v1/auth/login",
        data={"username": "owner@example.com", "password": "StrongPass123"},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_and_retrieve_lead(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com"},
        headers=auth_headers,
    )
    assert created.status_code == 201
    lead = created.json()
    assert lead["full_name"] == "Ada Lovelace"
    assert lead["status"] == "new"
    assert client.get(
        f"/api/v1/leads/{lead['id']}", headers=auth_headers
    ).status_code == 200


def test_list_filter_and_pagination(client: TestClient, auth_headers: dict[str, str]) -> None:
    client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com"},
        headers=auth_headers,
    )
    client.post(
        "/api/v1/leads",
        json={"full_name": "Grace Hopper", "phone": "+12025550123", "status": "qualified"},
        headers=auth_headers,
    )
    response = client.get(
        "/api/v1/leads",
        params={"status": "qualified", "limit": 1},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert [item["full_name"] for item in response.json()] == ["Grace Hopper"]


def test_duplicate_email_returns_conflict(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    payload = {"full_name": "Ada Lovelace", "email": "ada@example.com"}
    assert client.post("/api/v1/leads", json=payload, headers=auth_headers).status_code == 201
    duplicate = client.post(
        "/api/v1/leads",
        json={"full_name": "Another Lead", "email": "ada@example.com"},
        headers=auth_headers,
    )
    assert duplicate.status_code == 409


def test_create_requires_contact_method(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace"},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_update_and_delete_lead(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com"},
        headers=auth_headers,
    )
    lead_id = created.json()["id"]
    updated = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"status": "contacted", "company": "Babbage Labs"},
        headers=auth_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "contacted"
    assert client.delete(
        f"/api/v1/leads/{lead_id}", headers=auth_headers
    ).status_code == 204


def test_update_cannot_remove_last_contact_method(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com"},
        headers=auth_headers,
    )
    response = client.patch(
        f"/api/v1/leads/{created.json()['id']}",
        json={"email": None},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_users_cannot_access_each_others_leads(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/v1/leads",
        json={"full_name": "Private Lead", "email": "private@example.com"},
        headers=auth_headers,
    )
    lead_id = created.json()["id"]
    client.post(
        "/api/v1/auth/register",
        json={"email": "second@example.com", "password": "AnotherPass123"},
    )
    token = client.post(
        "/api/v1/auth/login",
        data={"username": "second@example.com", "password": "AnotherPass123"},
    ).json()["access_token"]
    second_headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/v1/leads", headers=second_headers).json() == []
    assert client.get(
        f"/api/v1/leads/{lead_id}", headers=second_headers
    ).status_code == 404
    assert client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"full_name": "Stolen"},
        headers=second_headers,
    ).status_code == 404
    assert client.delete(
        f"/api/v1/leads/{lead_id}", headers=second_headers
    ).status_code == 404


def test_lead_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/leads").status_code == 401

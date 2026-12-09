from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Lead  # noqa: F401


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        bind=engine,
        class_=Session,
        autoflush=False,
        autocommit=False,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_create_and_retrieve_lead(client: TestClient) -> None:
    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "company": "Analytical Engines",
    }
    created = client.post("/api/v1/leads", json=payload)

    assert created.status_code == 201
    lead = created.json()
    assert lead["full_name"] == "Ada Lovelace"
    assert lead["status"] == "new"
    assert lead["email"] == "ada@example.com"

    retrieved = client.get(f"/api/v1/leads/{lead['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == lead["id"]


def test_list_leads_supports_status_filter_and_pagination(
    client: TestClient,
) -> None:
    client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com"},
    )
    client.post(
        "/api/v1/leads",
        json={
            "full_name": "Grace Hopper",
            "phone": "+12025550123",
            "status": "qualified",
        },
    )

    response = client.get("/api/v1/leads", params={"status": "qualified", "limit": 1})

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["full_name"] == "Grace Hopper"


def test_duplicate_email_returns_conflict(client: TestClient) -> None:
    payload = {"full_name": "Ada Lovelace", "email": "ada@example.com"}
    assert client.post("/api/v1/leads", json=payload).status_code == 201

    response = client.post(
        "/api/v1/leads",
        json={"full_name": "Another Lead", "email": "ada@example.com"},
    )

    assert response.status_code == 409


def test_create_requires_a_contact_method(client: TestClient) -> None:
    response = client.post("/api/v1/leads", json={"full_name": "Ada Lovelace"})

    assert response.status_code == 422


def test_update_and_delete_lead(client: TestClient) -> None:
    created = client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com"},
    )
    lead_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"status": "contacted", "company": "Babbage Labs"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "contacted"
    assert updated.json()["company"] == "Babbage Labs"

    deleted = client.delete(f"/api/v1/leads/{lead_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/leads/{lead_id}").status_code == 404


def test_update_cannot_remove_last_contact_method(client: TestClient) -> None:
    created = client.post(
        "/api/v1/leads",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com"},
    )
    lead_id = created.json()["id"]

    response = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"email": None},
    )

    assert response.status_code == 422

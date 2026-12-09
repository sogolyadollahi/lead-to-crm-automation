# Lead-to-CRM Automation

A backend service for capturing, validating, and managing sales leads through a versioned REST API. The project is built with **Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL, and Alembic**.

## Features

- Create, retrieve, update, and delete leads through REST endpoints.
- Validate email addresses, lead status, field lengths, and contact information.
- Require at least one contact method (email or phone).
- Prevent duplicate non-null email addresses and return a clear HTTP 409 response.
- Filter leads by lifecycle status and paginate list responses.
- Persist data with SQLAlchemy and manage schema changes with Alembic.
- Run the API and PostgreSQL locally with Docker Compose.
- Exercise API behavior with isolated SQLite-backed integration tests.

## Architecture

```text
app/
├── api/routes/
│   ├── health.py       # Liveness endpoint
│   └── leads.py        # Lead CRUD endpoints
├── core/config.py      # Environment-based settings
├── db/
│   ├── base.py         # SQLAlchemy declarative base
│   └── session.py      # Engine and request-scoped sessions
├── models/lead.py      # Lead ORM model
├── schemas/lead.py     # Request and response validation
└── main.py             # FastAPI application
alembic/                # Database migrations
tests/                  # Unit and API integration tests
```

The API follows a layered structure: HTTP routing, Pydantic validation, SQLAlchemy persistence, and database migrations are kept separate.

## Requirements

- Python 3.12+
- Docker Desktop (for containerized execution)

## Run locally (PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Start PostgreSQL:

```powershell
docker compose up -d db
```

Apply database migrations:

```powershell
alembic upgrade head
```

Start the API:

```powershell
uvicorn app.main:app --reload
```

Open:
- Swagger UI: http://127.0.0.1:8000/docs
- Liveness: http://127.0.0.1:8000/health

## API

Base path: `/api/v1`

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/leads` | Create a lead |
| GET | `/leads` | List leads; supports `status`, `offset`, and `limit` |
| GET | `/leads/{lead_id}` | Retrieve one lead |
| PATCH | `/leads/{lead_id}` | Partially update a lead |
| DELETE | `/leads/{lead_id}` | Delete a lead |

Example request:

```http
POST /api/v1/leads
Content-Type: application/json

{
  "full_name": "Ada Lovelace",
  "email": "ada@example.com",
  "company": "Analytical Engines",
  "source": "website"
}
```

A lead must include an email address or phone number. Email addresses are unique when provided. Invalid payloads return HTTP 422; duplicate email addresses return HTTP 409; missing records return HTTP 404.

## Tests and quality checks

The API integration tests use an isolated in-memory SQLite database; they do not require a running PostgreSQL instance.

```powershell
pytest -v
ruff check . --select E4,E7,E9,F
```

GitHub Actions runs the same lint and test commands on pushes and pull requests.

## Docker

```powershell
docker compose up --build -d
docker compose ps
docker compose logs api
```

Apply migrations inside the API container:

```powershell
docker compose exec api alembic upgrade head
```

Stop containers while preserving the database volume:

```powershell
docker compose down
```

## Current scope and next steps

Implemented: lead CRUD, request validation, duplicate-email handling, status filtering, pagination, SQLAlchemy persistence, Alembic migration, Docker Compose, and API tests.

Planned: authentication and authorization, structured logging, asynchronous CRM synchronization, retry and idempotency handling, webhook delivery, lead scoring, and operational observability.

This repository is an actively developed portfolio project. Planned capabilities are intentionally listed separately from implemented functionality.

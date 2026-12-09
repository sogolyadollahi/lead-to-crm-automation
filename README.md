# Lead-to-CRM Automation

A backend service for capturing, validating, and managing sales leads through a versioned REST API. Built with **Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL, Alembic, Argon2, and JWT**.

## Features

- User registration and login with Argon2 password hashing.
- Signed JWT access tokens with configurable expiration.
- Protected lead endpoints using OAuth2 bearer authentication.
- Owner-scoped lead access: users can only list, retrieve, update, and delete their own leads.
- Lead CRUD, validated input, duplicate-email handling, status filtering, and pagination.
- PostgreSQL persistence, Alembic migrations, Docker Compose, and SQLite-backed API tests.
- GitHub Actions CI for linting and tests.

## Architecture

```text
app/
├── api/
│   ├── deps.py             # Current-user authentication dependency
│   └── routes/
│       ├── auth.py         # Registration, login, current profile
│       ├── health.py       # Liveness endpoint
│       └── leads.py        # Owner-scoped lead CRUD
├── core/
│   ├── config.py           # Environment settings and secret validation
│   └── security.py         # Argon2 hashing and JWT operations
├── db/                     # SQLAlchemy base and sessions
├── models/                 # User and Lead ORM models
└── schemas/                # Request and response validation
alembic/                    # Versioned database migrations
tests/                      # API and security integration tests
```

## Run locally (PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a unique secret in `.env` before deployment. For production, set `APP_ENV=production` and provide a random `SECRET_KEY` of at least 32 characters.

Start PostgreSQL, apply migrations, and run the API:

```powershell
docker compose up -d db
alembic upgrade head
uvicorn app.main:app --reload
```

- Swagger UI: http://127.0.0.1:8000/docs
- Liveness: http://127.0.0.1:8000/health

## Authentication API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/auth/register` | Create an account |
| POST | `/api/v1/auth/login` | Exchange email/password form data for a JWT |
| GET | `/api/v1/auth/me` | Return the authenticated user's profile |

Login accepts OAuth2 form fields: `username` (email) and `password`. Use the returned `access_token` as a bearer token.

Example registration:

```json
{
  "email": "ada@example.com",
  "password": "a-strong-password"
}
```

## Lead API

All lead endpoints require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/leads` | Create a lead owned by the authenticated user |
| GET | `/api/v1/leads` | List the current user's leads; supports `status`, `offset`, and `limit` |
| GET | `/api/v1/leads/{lead_id}` | Retrieve an owned lead |
| PATCH | `/api/v1/leads/{lead_id}` | Update an owned lead |
| DELETE | `/api/v1/leads/{lead_id}` | Delete an owned lead |

A lead must include an email address or phone number. Email addresses are unique when provided. Invalid payloads return HTTP 422, duplicate values return HTTP 409, missing or non-owned records return HTTP 404, and missing/invalid authentication returns HTTP 401.

## Database migrations

```powershell
alembic upgrade head
```

Migration `0002_add_users` creates the users table and adds an optional owner foreign key to existing leads. The owner column remains nullable to preserve pre-authentication records; all leads created through the authenticated API are assigned to the current user.

## Tests and quality checks

Tests use an isolated in-memory SQLite database and do not require PostgreSQL:

```powershell
pytest -v
ruff check . --select E4,E7,E9,F
```

GitHub Actions runs the same lint and test commands on pushes and pull requests.

## Docker

```powershell
docker compose up --build -d
docker compose exec api alembic upgrade head
docker compose ps
docker compose logs api
docker compose down
```

This is an actively developed portfolio project. External CRM synchronization, webhook delivery, retry/idempotency handling, lead scoring, and operational observability remain planned work.

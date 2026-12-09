# Lead-to-CRM Automation

A REST API for capturing and managing sales leads with authenticated, user-scoped access. The project demonstrates a practical Python backend: API design, data validation, relational persistence, authentication, database migrations, automated tests, and CI.

**Stack:** Python 3.12 · FastAPI · SQLAlchemy 2 · PostgreSQL · Alembic · Argon2 · JWT · Docker Compose · pytest · Ruff

## Problem and scope

A lead-management service needs more than CRUD endpoints. It must validate incoming data, persist it reliably, authenticate users, and prevent one user from accessing another user's records.

This project implements that backend foundation. It is a portfolio project and does not currently include integrations with external CRM platforms or production operations infrastructure.

## What is implemented

- Account registration and login, with passwords hashed using Argon2.
- Signed JWT access tokens with configurable expiration.
- Protected lead endpoints using OAuth2 bearer authentication.
- User-level data isolation: users can list, retrieve, update, and delete only their own leads.
- Lead CRUD with request validation, duplicate-email handling, status filtering, and pagination.
- PostgreSQL persistence and versioned Alembic migrations.
- Docker Compose for local services.
- API/security tests using an isolated in-memory SQLite database.
- GitHub Actions CI for linting and tests.

## Architecture

The application is organized by responsibility:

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

### Request and authentication flow

```mermaid
flowchart TD
    A[Client] --> B[FastAPI route]
    B --> C[Authentication dependency]
    C --> D{Valid bearer token?}
    D -- No --> E[401 Unauthorized]
    D -- Yes --> F[Resolve current user]
    F --> G[Lead service / query]
    G --> H[Filter by authenticated owner]
    H --> I[(Database)]
    I --> J[Validated response]
```

For protected lead operations, the authenticated user is resolved from the bearer token before the endpoint accesses lead data. Queries are scoped to that user, rather than relying on a client-supplied owner identifier.

## Key design decisions

| Decision | Rationale |
| --- | --- |
| Argon2 password hashing | Store password hashes rather than plaintext passwords. |
| Signed JWT access tokens | Support stateless bearer-token authentication for the API. |
| Owner-scoped queries | Enforce user-level data isolation on lead reads and mutations. |
| SQLAlchemy and PostgreSQL | Use a relational model for users, leads, and ownership relationships. |
| Alembic migrations | Keep schema changes versioned and repeatable. |
| SQLite integration tests | Run API tests in isolation without requiring a PostgreSQL service. |

### Data ownership and migration compatibility

Migration `0002_add_users` creates the users table and adds an optional owner foreign key to existing leads. The owner column remains nullable so records created before authentication was introduced are preserved. Leads created through the authenticated API are assigned to the current user.

### Security configuration

Set a unique `SECRET_KEY` in your local `.env` file. In production mode (`APP_ENV=production`), the application rejects example/development secrets and requires a randomly generated secret of at least 32 characters. Keep real secrets out of source control.

## Run locally (Windows PowerShell)

### 1. Create the environment and install dependencies

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and configure the database connection and a unique `SECRET_KEY`.

### 2. Start PostgreSQL and apply migrations

```powershell
docker compose up -d db
alembic upgrade head
```

### 3. Start the API

```powershell
uvicorn app.main:app --reload
```

The local API is available at:

- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI schema: http://127.0.0.1:8000/openapi.json
- Liveness endpoint: http://127.0.0.1:8000/health

Swagger UI can be used to inspect request schemas and try the endpoints interactively.

## API overview

### Authentication

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/auth/register` | Create an account |
| POST | `/api/v1/auth/login` | Exchange email/password form data for a JWT |
| GET | `/api/v1/auth/me` | Return the authenticated user's profile |

Login accepts OAuth2 form fields: `username` (the account email) and `password`. Use the returned `access_token` as a bearer token for protected endpoints.

Example registration body:

```json
{
  "email": "ada@example.com",
  "password": "a-strong-password"
}
```

### Leads

All lead endpoints require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/leads` | Create a lead for the authenticated user |
| GET | `/api/v1/leads` | List the current user's leads; supports `status`, `offset`, and `limit` |
| GET | `/api/v1/leads/{lead_id}` | Retrieve an owned lead |
| PATCH | `/api/v1/leads/{lead_id}` | Update an owned lead |
| DELETE | `/api/v1/leads/{lead_id}` | Delete an owned lead |

A lead must include an email address or phone number. Email addresses are unique when provided. Invalid payloads return HTTP 422; duplicate values return HTTP 409; missing or non-owned records return HTTP 404; missing or invalid authentication returns HTTP 401.

## Tests and code quality

The test suite uses an isolated in-memory SQLite database, so PostgreSQL is not required to run the API tests.

```powershell
pytest -v
ruff check . --select E4,E7,E9,F
```

GitHub Actions runs the lint and test commands on pushes and pull requests.

## Run with Docker Compose

```powershell
docker compose up --build -d
docker compose exec api alembic upgrade head
docker compose ps
docker compose logs api
docker compose down
```

## Current limitations and possible extensions

The current scope focuses on the authenticated lead-management API. The following are not implemented and should not be assumed to exist:

- External CRM synchronization.
- Webhook delivery, retry policies, and idempotency.
- Lead scoring or enrichment.
- Production deployment, centralized logging, metrics, and distributed tracing.
- Rate limiting and a full operational monitoring setup.

These are potential future extensions, not current features.

## Portfolio walkthrough

When presenting this project, focus on three engineering concerns:

1. **Authentication:** how credentials are hashed, how a JWT is issued, and how protected routes resolve the current user.
2. **Authorization and data isolation:** how every lead query is scoped to the authenticated owner, including read and mutation operations.
3. **Maintainability and verification:** how migrations, integration tests, and CI help keep the API consistent as it evolves.

A useful live demonstration is to register two accounts, authenticate as each account, create leads, and verify that neither account can retrieve or modify the other's records.

---

This repository is an actively developed portfolio project. Describe the implemented functionality accurately; do not present it as a production-hardened CRM platform.

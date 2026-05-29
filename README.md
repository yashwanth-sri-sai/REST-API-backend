# FastAPI GitHub Repository Tracker

A production-grade, async-first REST API service that integrates with the GitHub REST API to fetch and cache repository metadata locally in a PostgreSQL database using SQLAlchemy.

---

## 1. Project Overview

This service allows developers to track and monitor statistics for public GitHub repositories. Users submit a public GitHub repository URL, and the service asynchronously fetches metadata (such as star counts, forks, open issues, and default branch configurations) from the GitHub API and stores it locally. 

### Why the GitHub API was Selected
Integrating with the GitHub REST API provides a realistic upstream service integration pattern. It introduces complex real-world concerns such as rate limiting, redirect handling (for renamed/transferred repositories), timeout boundaries, and network reliability, making it an excellent target for verifying production-ready backend design patterns.

---

## 2. Architecture Summary

The service follows a **clean, layered architecture** to promote decoupling, maintainability, and scalability.

```
Request ──> [API Layer] ──> [Service Layer] ──> [Database/Data Layer]
                 │                 │
                 ▼                 ▼
        [Pydantic Schemas]  [GitHub Client] ──> Upstream GitHub API
```

### Architectural Layers
1. **API Layer (`app/api/`)**: Manages HTTP request routing, parameter extraction, response serialization (via Pydantic schemas), and endpoint metadata configurations. No business logic lives in this layer.
2. **Service Layer (`app/services/`)**: Orchestrates business rules, manages database transactions (unit of work), catches concurrency race conditions, and coordinates upstream data fetches.
3. **External Client Layer (`app/clients/`)**: Encapsulates all connection rules, authorization headers, and protocol formatting required to consume the upstream GitHub REST API.
4. **Data Access Layer (`app/db/` & `app/models/`)**: Manages the connection pool, handles session generation, and defines ORM entities.

### Request Flow (Example: `POST /repositories`)
1. **Request**: The client sends a POST payload containing `{"url": "https://github.com/tiangolo/fastapi"}`.
2. **Validation**: The Pydantic validator inside [RepositoryUrlRequest](file:///a:/THE%20ONE/app/schemas/repository.py#L98) parses and validates the URL format, extracting the `owner` and `repo` names while rejecting non-HTTPS, GitLab, or malformed inputs.
3. **Service Routing**: The API controller injects the database session and the GitHub Client, passing the URL to [RepositoryService.create_repository](file:///a:/THE%20ONE/app/services/repository_service.py#L15).
4. **Upstream Query**: The service calls [GitHubClient.fetch_repository](file:///a:/THE%20ONE/app/clients/github_client.py#L90), executing an asynchronous HTTP GET request.
5. **Database Transaction**: The fetched metadata is mapped to an ORM entity and saved. If a concurrent request attempts to write the same repository, database-level uniqueness constraints block the write, and the service catches the `IntegrityError`, rolls back the session, and raises a `DuplicateRepositoryError`.
6. **Response**: The API layer serializes the entity into a `RepositoryResponse` and returns it with a `201 Created` status code.

---

## 3. Tech Stack

* **FastAPI (Python 3.11+)**: Selected for its asynchronous capabilities, auto-generated OpenAPI documentation, and robust dependency injection system.
* **PostgreSQL**: Selected for its transaction isolation safety and JSON/indexing capabilities.
* **SQLAlchemy Async**: Used as the async Object-Relational Mapper (ORM) to handle non-blocking database queries.
* **Pydantic v2**: Used for request validation and serialization.
* **`httpx.AsyncClient`**: Used for non-blocking asynchronous HTTP requests to prevent blocking the event loop.
* **PyTest & PyTest-Asyncio**: Used for writing and running asynchronous tests.
* **Docker & Docker Compose**: Used to ensure reproducible environments.

---

## 4. Project Structure

```
project-root/
├── app/
│   ├── api/                   # Router controllers & route handlers
│   │   ├── v1/
│   │   │   ├── router.py      # Version 1 root router mounting routes
│   │   └── repository_routes.py # CRUD endpoint handlers
│   ├── clients/               # Upstream external service clients (GitHub API Client)
│   ├── core/                  # Configurations, custom exceptions, and logger setups
│   ├── db/                    # Database session generator & init utilities
│   ├── models/                # Database SQLAlchemy ORM mappings
│   ├── schemas/               # Input/Output validation Pydantic models
│   ├── services/              # Transactional business service logic layer
│   ├── tests/                 # Shared testing mock fixtures
│   └── main.py                # Server lifespan, CORS setup, and routers mounting
├── tests/                     # Automated testing suite
│   ├── fixtures/              # Reusable mock response payloads
│   ├── integration/           # Integration tests validating CRUD endpoints
│   └── unit/                  # Unit tests for validation, mappers, and services
├── .dockerignore              # Files excluded from Docker builds
├── .env                       # Local environment configurations (git ignored)
├── .env.example               # Template environment configuration file
├── .gitignore                 # Files excluded from Git
├── Dockerfile                 # Multi-stage production container build instructions
├── docker-compose.yml         # Container orchestration configuration
├── pytest.ini                 # PyTest environment configurations
├── requirements.txt           # Pinned python dependencies list
└── test_db_connection.py      # Database verification testing script
```

---

## 5. Prerequisites

* **Python**: `3.11` or higher.
* **PostgreSQL**: `14` or higher (if running locally without Docker).
* **Docker & Docker Compose**: Installed and active.
* **Git**: Installed.

---

## 6. Setup Instructions

### Option A: Local Development Setup

#### 1. Clone the repository
```bash
git clone <repository_url>
cd fastapi-backend-service
```

#### 2. Initialize Virtual Environment
* **Windows (PowerShell)**:
  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```
* **Linux / macOS**:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

#### 3. Install Dependencies
```bash
pip install -r requirements.txt
# Additional testing requirements
pip install pytest-mock aiosqlite asgi-lifespan
```

#### 4. Configure Environment
Copy the env template file:
```bash
cp .env.example .env
```
Update `.env` values (e.g., set database credentials and optionally your `GITHUB_TOKEN` to avoid rate limits).

#### 5. Database Setup (PgAdmin or psql)
Create a new PostgreSQL database:
```sql
CREATE DATABASE github_metadata;
```

#### 6. Start the Server
```bash
uvicorn app.main:app --reload --port 8000
```
*(On startup, database tables will automatically be created in PostgreSQL).*

---

### Option B: Docker Compose Setup (Recommended)

To run the entire service (FastAPI app + PostgreSQL database) with a single command:

```bash
# Build and run containers
docker compose up --build
```
This command automatically:
* Launches a PostgreSQL container and maps database volume data.
* Runs health checks until the database is ready.
* Builds the FastAPI container, validates configurations, runs migrations, and starts the server on `http://localhost:8000`.

---

## 7. Environment Variables

| Variable Name | Description | Required / Optional | Default Value | Example |
|---|---|---|---|---|
| `ENVIRONMENT` | Defines app mode (`development`/`production`/`testing`) | Optional | `"development"` | `production` |
| `DATABASE_URL` | Async PostgreSQL connection string | Required | None | `postgresql+asyncpg://postgres:postgres@db:5432/github_metadata` |
| `DB_POOL_SIZE` | SQLAlchemy connection pool size limit | Optional | `20` | `30` |
| `DB_MAX_OVERFLOW` | SQLAlchemy connection pool overflow limit | Optional | `10` | `15` |
| `DB_POOL_TIMEOUT` | Seconds to wait for a database connection | Optional | `30` | `15` |
| `GITHUB_API_BASE_URL`| Base URL for the GitHub REST API | Optional | `https://api.github.com` | `https://api.github.com` |
| `GITHUB_TOKEN` | Auth token for GitHub (prevents rate limits) | Optional | `""` | `ghp_xxxx` |
| `REQUEST_TIMEOUT` | Request timeout limit in seconds | Optional | `10.0` | `5.0` |
| `BACKEND_CORS_ORIGINS`| CORS origins allowed to access the service | Optional | `["*"]` | `http://localhost:3000,http://localhost:8000` |

---

## 8. API Reference

### POST `/api/v1/repositories`
Tracks a new GitHub repository, fetching metadata and saving it locally.

* **Payload**:
  ```json
  {
    "url": "https://github.com/tiangolo/fastapi"
  }
  ```
* **Success Response (`201 Created`)**:
  ```json
  {
    "id": 1,
    "github_id": 123456,
    "repository_name": "fastapi",
    "owner_name": "tiangolo",
    "full_name": "tiangolo/fastapi",
    "html_url": "https://github.com/tiangolo/fastapi",
    "description": "FastAPI framework, high performance...",
    "language": "Python",
    "stars_count": 85000,
    "forks_count": 6500,
    "open_issues_count": 120,
    "watchers_count": 85000,
    "default_branch": "master",
    "created_at": "2018-12-08T08:12:37Z",
    "updated_at": "2026-05-28T10:00:00Z",
    "last_fetched_at": "2026-05-28T19:00:00Z"
  }
  ```
* **Error Example - Duplicate (`409 Conflict`)**:
  ```json
  {
    "detail": "Repository 'tiangolo/fastapi' is already tracked in the database"
  }
  ```
* **Error Example - GitLab (`422 Unprocessable Entity`)**:
  ```json
  {
    "detail": "Validation failure: body -> url: GitLab repository URLs are not supported"
  }
  ```
* **Command**:
  ```bash
  curl -X POST "http://127.0.0.1:8000/api/v1/repositories" \
       -H "Content-Type: application/json" \
       -d '{"url": "https://github.com/tiangolo/fastapi"}'
  ```

### GET `/api/v1/repositories/{id}`
Retrieves a tracked repository from the local database by ID. (Does not query the live GitHub API).
* **Success Response (`200 OK`)**: Same schema as POST response.
* **Error Response (`404 Not Found`)**:
  ```json
  {
    "detail": "Repository with ID 1 not found in the local database."
  }
  ```
* **Command**:
  ```bash
  curl -X GET "http://127.0.0.1:8000/api/v1/repositories/1"
  ```

### PUT `/api/v1/repositories/{id}`
Re-fetches metadata from the live GitHub REST API and updates the local cache.
* **Success Response (`200 OK`)**: Same schema as POST response (contains updated fields and updated `last_fetched_at`).
* **Command**:
  ```bash
  curl -X PUT "http://127.0.0.1:8000/api/v1/repositories/1"
  ```

### DELETE `/api/v1/repositories/{id}`
Deletes a tracked repository's cache from the local database.
* **Success Response (`204 No Content`)**: Empty response body.
* **Command**:
  ```bash
  curl -X DELETE "http://127.0.0.1:8000/api/v1/repositories/1"
  ```

---

## 9. Error Handling

Global exception handlers intercept errors and return clean JSON responses:
* **`404 Not Found`**: Raised when a requested repository ID is missing locally or a repository is not found on GitHub.
* **`409 Conflict`**: Raised when attempting to track an already-indexed repository.
* **`422 Unprocessable Entity`**: Raised on validation failures (e.g. invalid URLs).
* **`502 Bad Gateway`**: Raised when the upstream GitHub API returns a `4xx` or `5xx` error.
* **`503 Service Unavailable`**: Raised when connection timeouts or DNS lookup issues prevent communicating with GitHub.

---

## 10. Testing

The project has a comprehensive testing suite with 34 tests, achieving high code coverage.

### Running the Tests
```bash
# Run all tests
python -m pytest -v

# Run only unit tests
python -m pytest tests/unit -v

# Run only integration tests
python -m pytest tests/integration -v
```

### Mocking Strategy
We use `pytest-mock` to stub HTTPX requests. Tests run against a mock implementation (`MockGitHubClient`), which simulates success, timeout, 404, or server failure states deterministically without making network requests.

### Database Isolation
Tests run against an in-memory SQLite database (`sqlite+aiosqlite:///:memory:`). Each test is wrapped in an isolated transaction that automatically rolls back after execution, ensuring a clean database for every test.

---

## 11. Docker Usage

### Build and Run Manually
```bash
# 1. Build Docker Image
docker build -t github-tracker-app .

# 2. Run Application Container (mounts local .env settings)
docker run -p 8000:8000 --env-file .env github-tracker-app
```

### Run Multi-Container Services
```bash
# Start backend and database services
docker compose up --build

# Run in background mode
docker compose up -d

# Stop services and drop volumes
docker compose down -v
```

---

## 12. Design Decisions & Trade-Offs

### FastAPI vs. Django/Flask
FastAPI was selected for its native async support, allowing it to handle concurrent tasks (such as waiting for external network I/O) efficiently. Django and Flask are historically synchronous, making them less suitable for highly concurrent, I/O-bound integrations.

### Async Architecture
The application is I/O-bound, spending most of its time waiting for PostgreSQL queries and upstream GitHub API requests. An async-first design allows a single Python process to handle thousands of concurrent requests by releasing execution control during I/O waits.

### Layered Architecture
Decoupling the API routing, services logic, client integration, and database mapping increases maintainability. While it introduces additional files, it ensures that changing a database driver or external integration requires modifications only in the corresponding layer.

---

## 13. Assumptions

* **GitHub Public Visibility**: The repository fetching logic assumes targeted repositories are public. Accessing private repositories requires configuring a valid `GITHUB_TOKEN`.
* **Rate Limits**: The default configuration assumes a rate limit limit of 60 requests per hour (GitHub's unauthenticated limit). Authenticated requests are required to support higher volume queries.

---

## 14. Troubleshooting

* **PostgreSQL Connection Refused**:
  * Ensure the Postgres server is running.
  * Verify the credentials in your `.env` file match the active database.
  * If running in Docker Compose, ensure the `web` container database URL points to `db` (host) instead of `localhost`.
* **GitHub Rate Limit Exceeded**:
  * Configure a valid `GITHUB_TOKEN` in your `.env` file to increase your rate limit to 5000 requests per hour.
* **SQLite Import Errors in Test Runner**:
  * Ensure you have installed the async SQLite driver `aiosqlite`.

---

## 15. Future Improvements

1. **Caching Layer**: Integrate Redis to cache repository requests, reducing queries to the database and upstream API.
2. **Rate Limiting**: Implement rate-limiting middleware to protect the service endpoints from abuse.
3. **Pagination**: Add paging parameters (`page`, `size`) to GET listing queries to prevent large payloads.
4. **Background Tasks**: Offload cache refresh tasks (`PUT /repositories/{id}`) to Celery or FastAPI background tasks.
5. **Prometheus Metrics**: Export service metrics (request latencies, database pool saturation, external error rates) to support system observability.

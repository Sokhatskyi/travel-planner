# Travel Planner API

A RESTful API for a travel company that helps travellers plan trips as collections of
**places** they want to visit. Each place is an artwork sourced from the
[Art Institute of Chicago API](https://api.artic.edu/docs/); a **project** groups
1–10 places, and once every place is marked visited the project is **completed**.

Built with **FastAPI**, **SQLAlchemy 2.0 (async)**, **PostgreSQL** and **asyncpg**.

## Features

- Full CRUD for **projects** (name, optional description, optional start date).
- Create a project together with its places in a single request.
- Add / list / get / update / delete **places**; mark a place visited (with notes).
- Places are imported by **external artwork id**, validated against the Art Institute
  API before they are stored.
- Business rules enforced: **max 10 places** per project, **no duplicate** artwork in a
  project, a project **cannot be deleted** while any place is visited.
- **Pagination & filtering** on listings (`page`/`size`; projects by `search` and
  `completed`; places by `visited`).
- **In-memory TTL caching** of Art Institute lookups, with request coalescing
  (single-flight) so concurrent lookups of the same id hit the upstream once.
- **HTTP Basic auth** on write endpoints.
- **Docker / docker-compose**, **Alembic** migrations, **OpenAPI/Swagger** docs and a
  **Postman** collection.

## Tech stack

| Area | Choice |
|------|--------|
| Web framework | FastAPI (async) · Python 3.13 |
| ORM / DB | SQLAlchemy 2.0 async · asyncpg · PostgreSQL |
| Migrations | Alembic (async) |
| HTTP client | httpx (async) |
| Validation / settings | Pydantic v2 · pydantic-settings |
| Tooling | uv · ruff · pytest (+ pytest-asyncio) |
| Container | Docker · docker-compose |

## Project layout

```
app/
  api/v1/routes/   # HTTP routes (health, projects, places, artworks)
  api/deps.py      # dependency injection
  core/            # config, security (Basic auth), exception handlers
  db/              # async engine, session, declarative base, mixins
  models/          # SQLAlchemy ORM models
  schemas/         # Pydantic request/response models
  repositories/    # data access (flush-only)
  services/        # business logic (explicit commits)
  clients/         # Art Institute of Chicago HTTP client
  cache.py         # in-memory TTL cache
alembic/           # migration environment + versions
docker/            # entrypoint + Postgres init scripts
tests/             # pytest suite (unit + integration against Postgres)
```

## Quickstart with Docker (recommended)

```bash
docker compose up --build
```

This starts PostgreSQL and the API. The container waits for the database, applies
migrations, then serves on **http://localhost:8000**. Interactive docs:
**http://localhost:8000/docs**.

The compose database also creates a `travel_planner_test` database used by the test
suite, and exposes Postgres on `localhost:5432`.

## Quickstart locally (uv)

Requires Python 3.13, [uv](https://docs.astral.sh/uv/), and a running PostgreSQL
(e.g. `docker compose up -d db`).

```bash
uv sync                                   # create venv + install deps
cp .env.example .env                      # configure environment
uv run alembic upgrade head               # apply migrations
uv run uvicorn app.main:app --reload      # serve on http://localhost:8000
```

## Environment variables

Configured via `.env` (see `.env.example`).

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | — | Async SQLAlchemy URL (`postgresql+asyncpg://…`) |
| `TEST_DATABASE_URL` | — | Database used by the integration tests |
| `ARTIC_API_BASE_URL` | `https://api.artic.edu/api/v1` | Art Institute API base URL |
| `ARTIC_HTTP_TIMEOUT` | `10.0` | Upstream HTTP timeout (seconds) |
| `CACHE_TTL_SECONDS` | `300` | TTL for cached artwork lookups |
| `BASIC_AUTH_USERNAME` | `admin` | Basic auth username (write endpoints) |
| `BASIC_AUTH_PASSWORD` | **required** | Basic auth password (no default — must be set) |
| `AUTH_ENABLED_FOR_READS` | `false` | Also require auth on read endpoints |

## Running tests

Integration tests run against a real PostgreSQL (`TEST_DATABASE_URL`); each test runs
in a transaction that is rolled back, so the database stays clean.

```bash
uv run pytest
```

## API reference

Base path: `/api/v1`. Interactive docs at `/docs`, schema at `/openapi.json`.
Write endpoints (POST/PATCH/DELETE) require HTTP Basic auth.

A ready-to-use **Postman collection** is provided at
[`postman/travel-planner.postman_collection.json`](postman/travel-planner.postman_collection.json):
import it, set the `base_url`/`username`/`password` collection variables, and the
create requests automatically capture `project_id`/`place_id` for the follow-up calls.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | – | Liveness |
| GET | `/ready` | – | Readiness (DB ping) |
| POST | `/projects` | ✅ | Create a project (optionally with places) |
| GET | `/projects` | – | List projects (`page`,`size`,`search`,`completed`) |
| GET | `/projects/{id}` | – | Get a project |
| PATCH | `/projects/{id}` | ✅ | Update name / description / start date |
| DELETE | `/projects/{id}` | ✅ | Delete (409 if any place is visited) |
| POST | `/projects/{id}/places` | ✅ | Add places by external id |
| GET | `/projects/{id}/places` | – | List places (`page`,`size`,`visited`) |
| GET | `/projects/{id}/places/{pid}` | – | Get a place |
| PATCH | `/projects/{id}/places/{pid}` | ✅ | Update notes / mark visited |
| DELETE | `/projects/{id}/places/{pid}` | ✅ | Remove a place |
| GET | `/artworks/search` | – | Search Art Institute artworks (cached) |
| GET | `/artworks/{external_id}` | – | Get one artwork / existence check (cached) |

### Example requests

```bash
# Create a project with two places (auth required for writes)
curl -u admin:change-me -X POST http://localhost:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d '{"name":"Chicago Art Tour","places":[{"external_id":27992,"notes":"Seurat"},{"external_id":28560}]}'

# Add a place to an existing project
curl -u admin:change-me -X POST http://localhost:8000/api/v1/projects/1/places \
  -H "Content-Type: application/json" \
  -d '{"places":[{"external_id":20684}]}'

# Mark a place visited
curl -u admin:change-me -X PATCH http://localhost:8000/api/v1/projects/1/places/1 \
  -H "Content-Type: application/json" -d '{"visited":true}'

# Deleting a project with a visited place is rejected with 409
curl -u admin:change-me -X DELETE http://localhost:8000/api/v1/projects/1
# -> 409 {"error":"project_has_visited_places","detail":"..."}

# Search artworks / look one up
curl "http://localhost:8000/api/v1/artworks/search?q=monet&limit=5"
curl "http://localhost:8000/api/v1/artworks/27992"
```

### Error responses

Errors share the shape `{"error": "<code>", "detail": "<message>"}`.

| Status | `error` code | When |
|--------|--------------|------|
| 401 | – | Missing/invalid Basic auth on a write |
| 404 | `project_not_found` / `place_not_found` / `artwork_not_found` | Unknown id |
| 409 | `duplicate_place` | Artwork already in the project |
| 409 | `place_limit_exceeded` | Project would exceed 10 places |
| 409 | `project_has_visited_places` | Deleting a project with visited places |
| 422 | `artwork_not_found` | A body-supplied external id doesn't exist upstream |
| 422 | – | Request body validation error |
| 502 | `upstream_unavailable` | Art Institute API timed out / 5xx |
| 503 | `upstream_rate_limited` | Art Institute API rate limit (429) |

> **Note on 404 vs 422 for artworks.** A direct `GET /artworks/{id}` for a missing id
> returns **404**. A missing external id supplied *inside a create/add body* is a request
> validation problem and returns **422** (`artwork_not_found`), so the client can see
> which item in the payload was invalid.

## Design notes

- **`completed` is derived, never stored** — computed from a project's places (has
  places and all visited). No status column to drift out of sync.
- **Layered architecture** — routes → services (business rules + explicit transaction
  boundaries) → repositories (flush only) → models. The Art Institute integration is
  isolated behind an httpx client and a caching service.
- **External validation before the write transaction** — artwork existence is checked
  (and details fetched) before opening the DB transaction, so no row locks are held
  across network I/O. The add-place path then locks the project row to enforce the
  10-place cap atomically.
- **Caching** is a small in-memory TTL cache (positive results plus short-lived 404s;
  upstream failures are never cached). Redis would be a drop-in replacement for a
  multi-process deployment; the API runs single-worker so the in-process cache is shared.

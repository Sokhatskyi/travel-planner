# Travel Planner API

RESTful API for planning trips as collections of **places** (artworks) to visit. A *project* groups 1–10 places sourced from the [Art Institute of Chicago API](https://api.artic.edu/docs/); when every place is visited, the project is completed.

> 🚧 **Work in progress.** Scaffolded with `uv`. Full build/run instructions, environment variables, and example requests are documented as milestones land.

## Stack
- **FastAPI** · Python 3.13 · **SQLAlchemy 2.0** (async) · **asyncpg** · **Alembic**
- **httpx** · **Pydantic v2** / pydantic-settings
- Tooling: **uv** · **ruff** · **pytest** (+ pytest-asyncio)
- **Docker** / docker-compose

## Quickstart (dev)
```bash
uv sync                                   # create the venv and install deps
cp .env.example .env                      # configure environment
uv run uvicorn app.main:app --reload      # (available once the app layer lands)
```

## Target layout
*Packages are created as features land (grown per milestone), so not all directories exist yet.*
```
app/
  api/v1/routes/   # HTTP routes
  core/            # config, security, exceptions
  db/              # engine, session, base
  models/          # SQLAlchemy ORM models
  schemas/         # Pydantic request/response models
  repositories/    # DB access
  services/        # business logic
  clients/         # Art Institute of Chicago HTTP client
tests/             # pytest suite (integration against Postgres)
```
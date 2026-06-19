.PHONY: install lint format test run migrate up down

install:
	uv sync

lint:
	uv run ruff check .

format:
	uv run ruff format .

test:
	uv run pytest

run:
	uv run uvicorn app.main:app --reload

migrate:
	uv run alembic upgrade head

up:
	docker compose up --build

down:
	docker compose down -v
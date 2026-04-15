# Task 1: Add Database Migrations

The app currently creates tables on startup with SQLAlchemy metadata. Replace that with a proper migration workflow.

## Goal

Implement Alembic migrations so schema changes are explicit, versioned, and reproducible.

## Required Work

- initialize Alembic in `backend/`
- configure Alembic to read `DATABASE_URL`
- create an initial migration covering all current models
- remove runtime dependency on `Base.metadata.create_all(...)` from app startup
- make startup resilient when the database is reachable but not yet migrated
- document migration commands in `README.md`
- ensure migrations run cleanly inside Docker Compose

## Acceptance Criteria

- a fresh database can be created by running Alembic migrations only
- the backend starts without calling `create_all()`
- `docker compose run --rm backend uv run alembic upgrade head` works


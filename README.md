# Life Dashboard MVP

Full-stack MVP for a goal and task tracking app built from `spec.md`.

## Stack

- `backend/`: FastAPI, SQLAlchemy 2.x, Pydantic, deterministic scheduling services, worker entry points, pytest
- `frontend/`: React, TypeScript, Vite, React Query
- Default runtime: Docker Compose with PostgreSQL, Redis, backend API, frontend UI, and worker containers
- Python dependency management: `uv`
- Node dependency management: `npm`

## Run The Stack

```bash
docker compose up --build
```

Services:

- frontend: `http://localhost:5173`
- backend API: `http://localhost:8000`
- postgres: `localhost:5432`
- redis: `localhost:6379`

The Compose stack includes:

- `backend`
- `frontend`
- `worker-planner`
- `worker-dispatcher`
- `worker-cleanup`
- `postgres`
- `redis`

Demo user seeded on backend startup:

- email: `demo@example.com`
- password: `password123`

## Test In Containers

Backend tests:

```bash
docker compose run --rm backend-test
```

Frontend verification build:

```bash
docker compose run --rm frontend-test
```

## Backend API

- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`
- `GET/POST/PATCH /goals`
- `GET/POST/PATCH /task-templates`
- `GET /tasks/today`
- `GET /tasks/upcoming`
- `PATCH /tasks/{id}/complete`
- `PATCH /tasks/{id}/skip`
- `PATCH /tasks/{id}/snooze`
- `POST /chat/message`
- `POST /devices/register-push-token`
- `GET/PATCH /notification-preferences`

Worker entry points inside the backend image:

- `uv run python -m app.workers.daily_planner`
- `uv run python -m app.workers.reminder_dispatcher`
- `uv run python -m app.workers.reminder_cleanup`

## Notes

- The LLM integration is isolated behind `AIService`; it is now configured for Anthropic with `ANTHROPIC_MODEL=claude-haiku-4-5-20251001` and still includes a deterministic parser fallback so the MVP works locally without API credentials.
- Push delivery is simulated in `notification_service.py` unless real FCM wiring is added.
- SQLAlchemy metadata is currently initialized on startup for fast local setup; migrations are the next hardening step if this moves beyond MVP.

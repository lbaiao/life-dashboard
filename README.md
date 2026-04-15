# Life Dashboard MVP

Full-stack MVP for a goal and task tracking app built from `spec.md`.

## Stack

- `backend/`: FastAPI, SQLAlchemy 2.x, Pydantic, deterministic scheduling services, worker entry points, pytest
- `frontend/`: React, TypeScript, Vite, React Query
- Default runtime: Docker Compose with PostgreSQL, Redis, backend API, frontend UI, and worker containers
- Mobile strategy: PWA in the short term, with Capacitor as the likely mid-term path if the product proves out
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
- `scheduler`
- `worker`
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

Run database migrations:

```bash
docker compose run --rm backend uv run alembic upgrade head
```

Inspect migration state:

```bash
docker compose run --rm backend uv run alembic current
```

Frontend verification build:

```bash
docker compose run --rm frontend-test
```

Frontend env for Firebase web push:

- `VITE_FIREBASE_API_KEY`
- `VITE_FIREBASE_AUTH_DOMAIN`
- `VITE_FIREBASE_PROJECT_ID`
- `VITE_FIREBASE_STORAGE_BUCKET`
- `VITE_FIREBASE_MESSAGING_SENDER_ID`
- `VITE_FIREBASE_APP_ID`
- `VITE_FIREBASE_MEASUREMENT_ID` (optional)
- `VITE_FIREBASE_VAPID_PUBLIC_KEY`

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

Worker process entry points inside the backend image:

- `uv run python -m app.workers.run_scheduler`
- `uv run python -m app.workers.run_worker`

Job callables scheduled through Redis/RQ:

- `app.workers.jobs.run_daily_planner_job`
- `app.workers.jobs.run_reminder_dispatcher_job`
- `app.workers.jobs.run_reminder_cleanup_job`

## Database Migrations

- Alembic config lives in `backend/alembic.ini`
- Migration scripts live in `backend/migrations/versions/`
- The backend container applies `alembic upgrade head` before starting the API
- Scheduler and worker containers also apply migrations before starting

## Notes

- The LLM integration is isolated behind `AIService`; it is now configured for Anthropic with `ANTHROPIC_MODEL=claude-haiku-4-5-20251001` and still includes a deterministic parser fallback so the MVP works locally without API credentials.
- Push delivery uses Firebase Cloud Messaging when `FCM_PROJECT_ID`, `FCM_CLIENT_EMAIL`, and `FCM_PRIVATE_KEY` are configured. If those values are absent, reminder dispatch falls back to a safe local no-op mode for development.
- The database schema is managed through Alembic migrations rather than runtime `create_all()`.
- Mobile delivery decision: ship as a PWA first, then evaluate a move to Capacitor for stronger mobile packaging and push support.
- The frontend now includes Firebase web-push wiring for the PWA path: service worker registration, permission request, token retrieval, and backend token registration. Real push still requires valid Firebase web config, a VAPID key, and HTTPS in deployed environments.
- Worker architecture now uses Redis-backed RQ services: a dedicated `scheduler` process registers recurring jobs and a dedicated `worker` process executes queued jobs from Redis.

## FCM Backend Configuration

Required backend env vars for real FCM delivery:

- `FCM_PROJECT_ID`
- `FCM_CLIENT_EMAIL`
- `FCM_PRIVATE_KEY`

Notes:

- `FCM_PRIVATE_KEY` should preserve embedded newlines. If stored as an env string, escaped `\n` values are converted back at runtime.
- when all three FCM vars are missing, dispatch uses a no-op development mode instead of failing the reminder loop
- when FCM is partially configured, dispatch treats that as an invalid configuration and records reminder failures

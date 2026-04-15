# Task 10: Align Repo Structure And Infra With The Spec

The app runs in Docker Compose, but the repository does not yet fully match the suggested structure or operational polish.

## Goal

Tighten project layout and operational setup so the repo is easier to hand off.

## Required Work

- add the missing `infra/` layout or move Compose/docker assets into it if desired
- add clear container commands for migrations, tests, and local startup
- review env var documentation for Anthropic, FCM, Postgres, Redis, and JWT
- remove stale references to old architecture decisions where necessary
- ensure the repo is self-describing for a new developer

## Acceptance Criteria

- directory structure and docs are coherent
- local setup, test, and migration workflows are easy to discover


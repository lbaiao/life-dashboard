# Task 4: Replace Looping Worker Containers With Real Scheduled Job Infrastructure

Redis is present, but the current workers are simple `while true` loops rather than real scheduled jobs.

## Goal

Use Redis-backed scheduling/queue infrastructure that matches the spec more closely.

## Required Work

- choose and integrate either APScheduler or RQ-based scheduling
- define jobs for:
  - daily planner
  - reminder dispatcher
  - reminder cleanup
- stop using shell sleep loops in `docker-compose.yml`
- ensure jobs are registered and observable in container logs
- make scheduling timezone-aware per user
- document how jobs are started in containers

## Acceptance Criteria

- Compose starts dedicated scheduler/worker services without shell loop hacks
- jobs run on schedule and invoke the existing service layer
- Redis is meaningfully used by the worker architecture


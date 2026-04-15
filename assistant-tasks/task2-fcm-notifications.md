# Task 2: Replace Simulated Push With Real FCM Integration

Push delivery is currently a stub that only logs reminder attempts.

## Goal

Implement real Firebase Cloud Messaging support for reminder delivery.

## Required Work

- add an FCM integration module under `backend/app/integrations/fcm/`
- load and validate `FCM_PROJECT_ID`, `FCM_CLIENT_EMAIL`, and `FCM_PRIVATE_KEY`
- send notifications to registered active device tokens
- capture per-send failures and persist useful error messages
- update reminder dispatch logic to use device tokens instead of the user id placeholder
- record `reminder_sent` and `reminder_failed` task events consistently
- preserve a safe no-op or test mode when FCM credentials are missing in local dev
- document required env vars and expected setup in `README.md`

## Acceptance Criteria

- dispatch uses real FCM requests when credentials are configured
- failures are recorded on the reminder row
- pending reminders are cancelled or advanced according to task state and retry rules


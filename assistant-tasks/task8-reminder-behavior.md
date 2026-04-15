# Task 8: Implement Full Reminder Rules From The Spec

Reminder handling exists, but quiet hours and window-aware retry behavior are still simplified.

## Goal

Bring reminder generation and retry behavior in line with the deterministic MVP rules.

## Required Work

- enforce quiet hours during reminder scheduling and dispatch
- make retry scheduling stay within the preferred time window when possible
- fall back to a valid local time before 21:00 if the original window is exhausted
- ensure completed/skipped tasks immediately cancel all pending reminders
- verify overdue and snoozed tasks behave consistently
- add tests for quiet hours and retry window logic

## Acceptance Criteria

- reminder retries obey quiet hours and window rules
- cancellation behavior is deterministic and covered by tests


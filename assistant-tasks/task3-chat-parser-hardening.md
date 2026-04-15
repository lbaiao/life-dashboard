# Task 3: Harden AI Parsing And Chat Execution

The current parser only handles a few phrase patterns and only partially supports the allowed intent set.

## Goal

Bring the chat layer closer to the spec-defined structured intent contract.

## Required Work

- expand `AIService` so the Anthropic path is the primary parser when configured
- enforce the full structured output contract using `ChatParseResult`
- support all allowed intents from the spec:
  - `create_goal`
  - `create_one_off_task`
  - `create_recurring_task`
  - `update_task_template`
  - `reschedule_task_instance`
  - `get_today_tasks`
  - `mark_task_complete`
  - `mark_task_skipped`
  - `unknown`
- validate parsed recurrence and enum values before writes
- improve target resolution for complete/skip/reschedule beyond naive title substring matching
- handle clarification responses cleanly when critical information is missing
- keep DB writes exclusively in backend services

## Acceptance Criteria

- parser output is strict and validated before mutation
- chat can create goals, recurring tasks, one-off tasks, and update templates
- chat can answer today-summary requests with usable results


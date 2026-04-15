# Chat Service Architecture

This document describes the current chat architecture for the Life Dashboard MVP.

## Summary

The chat system is a structured intent parser plus backend command dispatcher.

It is **not** a full autonomous agent system. The model does not directly mutate persistent state. Instead:

1. the parser interprets the user message
2. the backend validates the parsed result
3. backend services perform any state changes
4. chat history and assistant responses are persisted

This follows the product rule:

- AI interprets
- backend executes

## High-Level Flow

1. The frontend sends `POST /chat/message`
2. [backend/app/api/routes/chat.py](/home/lucas/dev/life-dashboard/backend/app/api/routes/chat.py) calls `ChatService`
3. `ChatService` stores the user message in `chat_messages`
4. `ChatService` asks `AIService` to parse the message into `ChatParseResult`
5. `ChatService` dispatches the parsed intent to backend domain services
6. The assistant response is stored in `chat_messages`
7. The API returns:
   - assistant message
   - action result metadata
   - message history

## Main Components

### 1. Route Layer

File:

- [backend/app/api/routes/chat.py](/home/lucas/dev/life-dashboard/backend/app/api/routes/chat.py)

Responsibilities:

- authenticate the user
- receive the message payload
- call `ChatService`
- return the structured response

### 2. Chat Orchestration Layer

File:

- [backend/app/services/chat_service.py](/home/lucas/dev/life-dashboard/backend/app/services/chat_service.py)

Responsibilities:

- persist user chat messages
- call the parser
- branch by parsed intent
- route all writes through backend services
- persist assistant responses
- assemble response payloads for the client

This layer is the main coordinator for chat behavior.

### 3. Parser Layer

File:

- [backend/app/services/ai_service.py](/home/lucas/dev/life-dashboard/backend/app/services/ai_service.py)

Responsibilities:

- produce a `ChatParseResult`
- use Anthropic structured parsing when configured
- fall back to deterministic rules when Anthropic is unavailable or parsing fails

The parser is responsible for:

- intent detection
- extracting goal/template/task payloads
- identifying target references
- deciding whether clarification is needed

### 4. Structured Parser Contract

File:

- [backend/app/schemas/chat.py](/home/lucas/dev/life-dashboard/backend/app/schemas/chat.py)

Core schema:

- `ChatParseResult`

Allowed intents:

- `create_goal`
- `create_one_off_task`
- `create_recurring_task`
- `update_task_template`
- `reschedule_task_instance`
- `get_today_tasks`
- `mark_task_complete`
- `mark_task_skipped`
- `unknown`

Important rule:

- parser output must conform to the schema before execution

### 5. Domain Execution Layer

Primary files:

- [backend/app/services/task_service.py](/home/lucas/dev/life-dashboard/backend/app/services/task_service.py)
- [backend/app/services/scheduling_service.py](/home/lucas/dev/life-dashboard/backend/app/services/scheduling_service.py)

Responsibilities:

- create goals
- create templates
- create task instances
- update templates
- resolve matching tasks/templates
- complete/skip/reschedule tasks
- create reminders

This is where state mutation happens.

## Current Intent Execution Mapping

### `create_goal`

- handled in `ChatService`
- creates a goal if one with the same title does not already exist for the user

### `create_one_off_task`

- handled in `ChatService`
- creates a task instance scheduled for a default local time
- creates a reminder for that task

### `create_recurring_task`

- handled in `ChatService`
- optionally creates or links a goal
- creates a recurring task template
- triggers daily task generation

### `update_task_template`

- handled in `ChatService`
- resolves a task template from `target_reference`
- applies partial updates through `update_template()`

### `reschedule_task_instance`

- handled in `ChatService`
- resolves a task instance from `target_reference`
- reschedules it through a backend service helper

### `get_today_tasks`

- handled in `ChatService`
- reads today and overdue tasks
- returns a deterministic summary string

### `mark_task_complete`

- handled in `ChatService`
- resolves a task instance from `target_reference`
- updates status through backend mutation service

### `mark_task_skipped`

- handled in `ChatService`
- resolves a task instance from `target_reference`
- updates status through backend mutation service

### `unknown`

- no state change
- returns clarification or fallback assistant text

## Intent Detection Strategy

There are two parser paths.

### Anthropic Path

When `ANTHROPIC_API_KEY` is configured:

- `AIService` calls Anthropic
- the model is asked to return structured output matching `ChatParseResult`
- this is the primary parser path

### Rule Fallback Path

When Anthropic is unavailable or parsing fails:

- deterministic regex and phrase matching is used
- this covers the main MVP commands

Examples:

- `create goal read more books`
- `remind me to buy groceries every saturday morning`
- `remind me to file tax receipt`
- `set buy groceries to high priority`
- `move reading to tomorrow`
- `complete groceries`

## Data Persistence

Chat-related persistence currently includes:

- user message rows in `chat_messages`
- assistant message rows in `chat_messages`
- structured parser result stored alongside assistant messages

Domain data changes can include:

- `goals`
- `task_templates`
- `task_instances`
- `reminders`
- `task_events`

## Validation Boundary

The architecture intentionally keeps the model away from direct writes.

Validation happens in backend code before mutations:

- recurrence validation
- enum constraints via schemas/models
- user ownership checks
- task/template lookup limited to the authenticated user

## Target Resolution

Current task/template resolution is heuristic, not ID-driven.

Helpers:

- `resolve_task_instance()`
- `resolve_task_template()`

Behavior:

- normalize reference text
- score title overlap
- choose the best candidate for the authenticated user

This is safer than raw substring matching, but still not a full disambiguation flow.

## Clarification Model

If a request is not safely actionable:

- parser returns `needs_clarification=true`
- `clarification_question` is set
- `ChatService` returns that text to the user
- no state mutation is performed

## What This Architecture Is Not

It is not:

- a multi-step autonomous agent
- a tool-loop system with iterative planning
- a self-directed scheduler
- a direct model-to-database architecture

This is deliberate. The product is currently optimized for:

- reliability
- predictable writes
- deterministic reminders
- easier debugging

## Current Strengths

- clear parser/executor separation
- structured outputs
- backend-owned writes
- deterministic fallback when the LLM is unavailable
- straightforward testing surface

## Current Limitations

- target resolution is still heuristic
- clarification is single-step and text-only
- no user-facing disambiguation flow for ambiguous matches
- parser fallback still relies on pattern coverage rather than broad natural-language understanding
- assistant response generation is simple and not deeply conversational

## Recommended Near-Term Evolution

Without changing the fundamental architecture:

- improve parser coverage
- add stronger disambiguation if ambiguity becomes a real user problem
- separate parser output from assistant wording more cleanly
- add more formal intent-handler registration if the intent surface grows

The recommended direction is to keep this as a constrained parser-plus-dispatch system rather than turning it into a full agentic workflow for MVP task execution.

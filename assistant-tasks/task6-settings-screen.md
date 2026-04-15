# Task 6: Complete The Settings Screen

Settings currently show a hard-coded timezone and only expose a push on/off toggle.

## Goal

Make settings match the backend capabilities and the spec.

## Required Work

- fetch the authenticated user profile and display the actual timezone
- allow timezone updates
- allow editing quiet hours start/end
- expose retry settings if keeping them user-editable
- register push tokens from the frontend when applicable
- improve persistence and validation around settings form state

## Acceptance Criteria

- timezone is real, not hard-coded
- quiet hours can be edited from the UI
- notification preferences fully round-trip through the API


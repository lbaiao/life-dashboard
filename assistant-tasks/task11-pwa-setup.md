# Task 11: Set Up PWA Delivery For The Current Frontend

The short-term mobile direction is now PWA. Capacitor is a likely mid-term follow-up if the app proves out.

## Goal

Make the current Vite frontend installable and mobile-friendly as a Progressive Web App.

## Required Work

- add a web app manifest
- add icons and basic theme/app metadata
- add a service worker setup appropriate for a Vite-based PWA
- ensure installability checks pass
- make the shell and navigation work cleanly on mobile homescreen launch
- document local and production PWA expectations
- keep the setup compatible with later Capacitor adoption
- coordinate with future FCM web-push work so the service worker story does not conflict

## Acceptance Criteria

- the frontend can be installed as a PWA in supported browsers
- manifest and service worker are present and wired correctly
- mobile launch behavior feels intentional rather than like a plain desktop page shrunk down


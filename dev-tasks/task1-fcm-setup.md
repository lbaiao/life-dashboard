# FCM Setup Checklist

This project will use PWA delivery in the short term, so FCM setup needs to cover web push first. Keep the backend design compatible with a later Capacitor mobile client.

## 1. Firebase Project

- create a Firebase project
- enable Cloud Messaging
- register a Web app in Firebase

## 2. Server Credentials

- create a service account with permission to send FCM messages
- decide whether the backend will use:
  - `GOOGLE_APPLICATION_CREDENTIALS` pointing at a service-account JSON file
  - or explicit credential loading from env/secret storage
- make sure these backend env vars are configured:
  - `FCM_PROJECT_ID`
  - `FCM_CLIENT_EMAIL`
  - `FCM_PRIVATE_KEY`

## 3. Web Push Requirements For The PWA

- generate a Web Push `VAPID` key pair in Firebase
- expose the public VAPID key to the frontend
- add an FCM service worker file to the frontend
- request browser notification permission from the user
- obtain the FCM registration token in the frontend
- send that token to `POST /devices/register-push-token`
- serve the app over `HTTPS` in real environments

## 4. Backend Work Needed

- replace the simulated push sender with real FCM send logic
- send to stored active device tokens, not placeholder user ids
- persist delivery failures and status updates on reminders
- keep a local no-op/dev fallback when FCM credentials are absent

## 5. Local / Staging Expectations

- local dev can keep notifications disabled or simulated if browser push is not configured
- staging/production should use real HTTPS and real Firebase credentials
- test end to end with:
  - permission granted in the browser
  - token registration stored in the backend
  - a due reminder dispatched through FCM

## 6. Mid-Term Capacitor Follow-Up

When the app moves to Capacitor:

- register Android and iOS apps in Firebase
- configure APNs for iOS delivery
- add Capacitor push notification plugins and token registration flows
- keep the backend token model generic enough to support both web and native clients

## 7. Remaining Config Still Needed

These values are still required before web push will work end to end.

### Backend env

- `FCM_PROJECT_ID`
- `FCM_CLIENT_EMAIL`
- `FCM_PRIVATE_KEY`

Notes:

- `FCM_PRIVATE_KEY` must preserve the full private key contents
- if stored in `.env`, escaped `\n` line breaks must remain intact so the backend can convert them back at runtime

### Frontend env

- `VITE_FIREBASE_API_KEY`
- `VITE_FIREBASE_AUTH_DOMAIN`
- `VITE_FIREBASE_PROJECT_ID`
- `VITE_FIREBASE_STORAGE_BUCKET`
- `VITE_FIREBASE_MESSAGING_SENDER_ID`
- `VITE_FIREBASE_APP_ID`
- `VITE_FIREBASE_VAPID_PUBLIC_KEY`
- `VITE_FIREBASE_MEASUREMENT_ID` is optional

### Firebase console work

- create the Firebase Web app and copy its config values into the `VITE_FIREBASE_*` env vars
- generate or locate the Web Push `VAPID` public key and set `VITE_FIREBASE_VAPID_PUBLIC_KEY`
- confirm Cloud Messaging is enabled for the Firebase project

### Browser / deployment requirements

- run the deployed app over `HTTPS`
- open the app in a browser that supports service workers and web push
- grant notification permission when prompted

### Runtime validation checklist

- the Settings screen can successfully run `Enable Browser Push`
- the backend receives and stores the token via `POST /devices/register-push-token`
- a due reminder can be dispatched and marked `sent`
- a browser notification appears for that registered device

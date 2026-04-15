/// <reference lib="WebWorker" />

import { initializeApp } from "firebase/app";
import { getMessaging, onBackgroundMessage, type MessagePayload } from "firebase/messaging/sw";

declare const self: ServiceWorkerGlobalScope;

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
  measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID,
};

const hasConfig = Object.values(firebaseConfig).filter((_, index) => index !== 6).every(Boolean);

if (hasConfig) {
  const app = initializeApp(firebaseConfig);
  const messaging = getMessaging(app);

  onBackgroundMessage(messaging, (payload: MessagePayload) => {
    const title = payload.notification?.title ?? "Reminder";
    const body = payload.notification?.body ?? "You have a task reminder.";
    self.registration.showNotification(title, {
      body,
      data: payload.data,
    });
  });
}

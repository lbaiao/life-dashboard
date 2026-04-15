import { getToken, onMessage, type MessagePayload } from "firebase/messaging";

import { api } from "../api/client";
import { getFirebaseConfig, getFirebaseMessaging, getPublicVapidKey } from "./firebase";

let listenerAttached = false;

async function registerMessagingServiceWorker(): Promise<ServiceWorkerRegistration> {
  if (!("serviceWorker" in navigator)) {
    throw new Error("Service workers are not supported in this browser.");
  }
  const serviceWorkerUrl = new URL("../sw/firebase-messaging-sw.ts", import.meta.url);
  return navigator.serviceWorker.register(serviceWorkerUrl, { type: "module" });
}

export async function enablePushNotifications(token: string): Promise<string> {
  const config = getFirebaseConfig();
  if (!config) {
    throw new Error("Firebase web configuration is missing.");
  }
  const vapidKey = getPublicVapidKey();
  if (!vapidKey) {
    throw new Error("VAPID public key is missing.");
  }
  if (!("Notification" in window)) {
    throw new Error("Notifications are not supported in this browser.");
  }

  const permission = await Notification.requestPermission();
  if (permission !== "granted") {
    throw new Error("Notification permission was not granted.");
  }

  const messaging = await getFirebaseMessaging();
  if (!messaging) {
    throw new Error("Firebase Cloud Messaging is not supported in this browser.");
  }

  const registration = await registerMessagingServiceWorker();
  const deviceToken = await getToken(messaging, {
    vapidKey,
    serviceWorkerRegistration: registration,
  });
  if (!deviceToken) {
    throw new Error("Firebase did not return a device token.");
  }

  await api<{ status: string }>("/devices/register-push-token", {
    method: "POST",
    token,
    body: JSON.stringify({ provider: "fcm", token: deviceToken }),
  });

  if (!listenerAttached) {
    onMessage(messaging, (payload: MessagePayload) => {
      const title = payload.notification?.title ?? "Reminder";
      const body = payload.notification?.body ?? "You have a new reminder.";
      if (Notification.permission === "granted") {
        new Notification(title, { body });
      }
    });
    listenerAttached = true;
  }

  return deviceToken;
}

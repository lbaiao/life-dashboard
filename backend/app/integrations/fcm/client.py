from __future__ import annotations

from functools import lru_cache

import firebase_admin
from firebase_admin import credentials, messaging

from app.core.config import Settings, get_settings

APP_NAME = "life-dashboard-fcm"


class FCMConfigurationError(RuntimeError):
    pass


class FCMClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.mode = self._resolve_mode()
        self.app = self._init_app() if self.mode == "configured" else None

    def _resolve_mode(self) -> str:
        values = [self.settings.fcm_project_id, self.settings.fcm_client_email, self.settings.fcm_private_key]
        if not any(values):
            return "noop"
        if not all(values):
            raise FCMConfigurationError("Incomplete FCM configuration: FCM_PROJECT_ID, FCM_CLIENT_EMAIL, and FCM_PRIVATE_KEY are all required")
        return "configured"

    def _init_app(self):
        try:
            return firebase_admin.get_app(APP_NAME)
        except ValueError:
            private_key = (self.settings.fcm_private_key or "").replace("\\n", "\n")
            credential = credentials.Certificate(
                {
                    "type": "service_account",
                    "project_id": self.settings.fcm_project_id,
                    "private_key": private_key,
                    "client_email": self.settings.fcm_client_email,
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            )
            return firebase_admin.initialize_app(
                credential,
                options={"projectId": self.settings.fcm_project_id},
                name=APP_NAME,
            )

    @property
    def is_noop(self) -> bool:
        return self.mode == "noop"

    def send_notification(self, token: str, title: str, body: str, data: dict[str, str] | None = None) -> str:
        if self.is_noop:
            return "noop"
        message = messaging.Message(
            token=token,
            notification=messaging.Notification(title=title, body=body),
            data=data or {},
        )
        return messaging.send(message, app=self.app)


@lru_cache
def get_fcm_client() -> FCMClient:
    return FCMClient(get_settings())

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Life Dashboard MVP"
    app_env: str = "development"
    app_base_url: str = "http://localhost:5173"
    database_url: str = "sqlite:///./life_dashboard.db"
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-haiku-4-5-20251001"
    fcm_project_id: str | None = None
    fcm_client_email: str | None = None
    fcm_private_key: str | None = None
    jwt_secret: str = Field(default="dev-secret-change-me", min_length=8)
    jwt_algorithm: str = "HS256"
    access_token_expiry_minutes: int = 60 * 24 * 7
    seed_demo_user_email: str = "demo@example.com"
    seed_demo_user_password: str = "password123"

    @property
    def fcm_credentials_present(self) -> bool:
        values = [self.fcm_project_id, self.fcm_client_email, self.fcm_private_key]
        return any(values)


@lru_cache
def get_settings() -> Settings:
    return Settings()

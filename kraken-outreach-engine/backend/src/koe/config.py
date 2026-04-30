import json
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class KOESettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str
    anthropic_api_key: str = ""

    mock_integrations: bool = False
    prospecting_provider: str = "apollo"
    apollo_api_key: str = ""

    email_sender: str = "gmail"
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_refresh_token: str = ""

    email_verification_provider: str = "hunter"
    hunter_api_key: str = ""

    outreach_require_approval: bool = True
    reply_autoreply_categories: list[str] = Field(
        default=["ooo", "unsubscribe", "wrong_person"]
    )

    orchestration_backend: str = "celery"

    ghl_sync_mode: str = "push_only"
    ghl_api_key: str = ""

    max_first_touch_sends_per_day: int = 50

    @field_validator("reply_autoreply_categories", mode="before")
    @classmethod
    def parse_categories(cls, v):
        if isinstance(v, str):
            # Handle both JSON array and comma-separated string
            if v.startswith("["):
                return json.loads(v)
            return [c.strip() for c in v.split(",") if c.strip()]
        return v


@lru_cache(maxsize=1)
def get_settings() -> KOESettings:
    return KOESettings()

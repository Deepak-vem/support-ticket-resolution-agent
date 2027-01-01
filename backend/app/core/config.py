"""Application settings.

Values are read from environment variables, falling back to the repository
root ``.env`` file when present. Every setting has a safe local-development
default so the API and the test suite can start without any secrets; AI
generation simply reports itself as unconfigured until the user supplies
their own Azure OpenAI resource in ``.env`` (see ``.env.example``).

Placeholder values copied verbatim from ``.env.example`` (``your-...``,
``change-me...``) are treated as unset, so a fresh checkout never tries to
call a placeholder endpoint.
"""

from pathlib import Path
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"

_PLACEHOLDER_PREFIXES = ("your-", "your_", "change-me", "change_me", "<")


def _is_placeholder(value: str) -> bool:
    lowered = value.strip().lower()
    return not lowered or lowered.startswith(_PLACEHOLDER_PREFIXES) or "your-resource-name" in lowered


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT_ENV_FILE), extra="ignore")

    app_name: str = "Support Ticket Resolution Agent"
    app_version: str = "0.1.0"

    # Safe local defaults; override in .env for shared/production deployments.
    database_url: str = "sqlite:///./support_agent.db"
    redis_url: str | None = "redis://localhost:6379/0"
    default_org_id: str = "org_primary"
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    kb_storage_path: str = "data/kb"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Bring your own Azure OpenAI resource. Unset = AI generation disabled.
    azure_openai_api_key: str | None = None
    azure_openai_endpoint: str | None = None
    azure_openai_api_version: str | None = None
    azure_openai_deployment_name: str | None = None
    azure_openai_chat_deployment: str | None = None
    azure_openai_embedding_deployment: str | None = None

    zendesk_webhook_token: str | None = None

    # Reserved for future auth; unused by the current placeholder auth routes.
    jwt_secret: str | None = None

    @field_validator(
        "azure_openai_api_key",
        "azure_openai_endpoint",
        "azure_openai_api_version",
        "azure_openai_deployment_name",
        "azure_openai_chat_deployment",
        "azure_openai_embedding_deployment",
        "zendesk_webhook_token",
        "jwt_secret",
        mode="before",
    )
    @classmethod
    def _blank_or_placeholder_is_unset(cls, value: Any) -> Any:
        if isinstance(value, str) and _is_placeholder(value):
            return None
        return value

    @field_validator(
        "database_url",
        "default_org_id",
        "chroma_host",
        "kb_storage_path",
        "cors_origins",
        mode="before",
    )
    @classmethod
    def _blank_falls_back_to_default(cls, value: Any, info: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return cls.model_fields[info.field_name].default
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()

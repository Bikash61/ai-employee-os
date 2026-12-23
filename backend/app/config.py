from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://agency:agency@localhost:5432/agency"
    # Set to false only for local development over plain http.
    cookie_secure: bool = True
    session_hours: int = 12
    business_timezone: str = "Australia/Sydney"

    # Provider keys stay on the server. The API only ever reports whether one is set.
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_api_key: str = ""
    anthropic_base_url: str = "https://api.anthropic.com/v1"

    model_timeout_seconds: int = 120
    # Must exceed twice the model timeout (first model, then its backup), or a slow run is picked up twice.
    lease_seconds: int = 300
    worker_threads: int = 4
    worker_poll_seconds: float = 1.0


@lru_cache
def get_settings() -> Settings:
    return Settings()

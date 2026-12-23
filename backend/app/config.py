
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application settings
    app_name: str = "EduMind AI"
    app_env: str = "development"

    # MongoDB settings
    mongodb_uri: str
    database_name: str = "edumind_ai"

    # AI settings
    groq_api_key: str | None = None

    # Authentication settings
    session_cookie_name: str = "edumind_session"
    session_ttl_days: int = 7

    # False for localhost development.
    # Enable HTTPS and set this to true in production.
    cookie_secure: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()

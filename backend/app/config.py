from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    app_name: str = "EduMind AI"

    app_env: str = "development"

    mongodb_uri: str

    database_name: str = "edumind_ai"

    groq_api_key: str | None = None

    session_cookie_name: str = "edumind_session"

    session_ttl_days: int = 7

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
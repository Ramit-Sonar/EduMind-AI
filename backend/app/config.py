
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application settings
    app_name: str = "EduMind AI"
    app_env: str = "development"

    # MongoDB settings
    mongodb_uri: str
    database_name: str = "edumind_ai"

    # AI provider settings (we will use this later)
    groq_api_key: str | None = None

    # Load values from the .env file
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


@lru_cache
def get_settings():
    # Create settings only once and reuse them
    return Settings()


settings = get_settings()

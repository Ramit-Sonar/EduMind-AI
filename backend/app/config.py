
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "EduMind AI"
    app_env: str = "development"

    # MongoDB configuration
    mongodb_uri: str
    database_name: str = "edumind_ai"

    # Groq AI configuration
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-120b"

    # Session configuration
    session_cookie_name: str = "edumind_session"
    session_ttl_days: int = 7
    cookie_secure: bool = False

    # Cloudinary configuration
    cloudinary_cloud_name: str
    cloudinary_api_key: str
    cloudinary_api_secret: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()

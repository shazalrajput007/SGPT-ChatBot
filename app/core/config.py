from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "SGPT-ChatBot"
    DEBUG: bool = False

    # Groq
    GROQ_API_KEY: str
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # Neon (Phase 2 mein use hoga)
    DATABASE_URL: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
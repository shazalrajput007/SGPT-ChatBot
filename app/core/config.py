from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "ChatGPT Clone"
    DEBUG: bool = False

    # Groq
    GROQ_API_KEY: str
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # Neon Postgres
    DATABASE_URL: str | None = None

    @field_validator("DATABASE_URL")
    @classmethod
    def use_psycopg3_driver(cls, value: str | None) -> str | None:
        # Neon "postgresql://" deta hai; SQLAlchemy ko driver ka naam chahiye
        if not value:
            return value
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return value.replace(prefix, "postgresql+psycopg://", 1)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
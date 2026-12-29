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

    # Cohere
    COHERE_API_KEY: str | None = None

    #cohere Embeddings
    COHERE_EMBED_MODEL: str = "embed-multilingual-v3.0"

    #Tavily
    TAVILY_API_KEY: str = ""

    # Neon Postgres
    DATABASE_URL: str | None = None

    # Auth
    SECRET_KEY: str
    BASE_URL: str = "http://127.0.0.1:8000"
    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None
    JWT_EXPIRE_DAYS: int = 7

    @field_validator("DATABASE_URL")
    @classmethod
    def use_psycopg3_driver(cls, value: str | None) -> str | None:
        if not value:
            return value
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return value.replace(prefix, "postgresql+psycopg://", 1)
        return value

    @property
    def base_url(self) -> str:
        return self.BASE_URL.rstrip("/")

    @property
    def cookie_secure(self) -> bool:
        # HTTPS (Vercel) par Secure cookie, local http par nahi
        return self.base_url.startswith("https://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
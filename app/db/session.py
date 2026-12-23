from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


@lru_cache
def get_engine():
    url = get_settings().DATABASE_URL
    if not url:
        raise RuntimeError("DATABASE_URL set nahi hai")

    return create_engine(
        url,
        # Serverless mein har invocation alag hoti hai. Connection pooling Neon ka
        # pooler (PgBouncer) karta hai, isliye SQLAlchemy ka apna pool nahi chahiye.
        poolclass=NullPool,
        # PgBouncer ke sath prepared statements ke masle se bachne ke liye band
        connect_args={"prepare_threshold": None},
    )


@lru_cache
def get_session_factory():
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)
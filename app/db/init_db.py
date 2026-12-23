from sqlalchemy import text

import app.models  # noqa: F401  (models register karne ke liye)
from app.db.base import Base
from app.db.session import get_engine


def init_db() -> None:
    engine = get_engine()

    # pgvector extension (Phase 6 mein kaam aayegi)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

    Base.metadata.create_all(engine)
    print("Tables ban gayi:", ", ".join(Base.metadata.tables.keys()))


if __name__ == "__main__":
    init_db()
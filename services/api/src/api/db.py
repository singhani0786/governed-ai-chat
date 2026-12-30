import os
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from api.schemas import ApiError


@lru_cache(maxsize=4)
def get_engine(database_url: str) -> Engine:
    """Create and cache a SQLAlchemy engine with bounded PostgreSQL timeouts."""
    connect_args: dict[str, object] = {}
    if database_url.startswith("postgresql"):
        connect_args = {
            "connect_timeout": 2,
            "options": "-c statement_timeout=2000",
        }
    return create_engine(database_url, pool_pre_ping=True, connect_args=connect_args)


def check_database_ready(db: Session) -> None:
    """Verify PostgreSQL connectivity using a bounded health query."""
    db.execute(text("SELECT 1"))


def get_db() -> Iterator[Session]:
    """Yield a database session scoped to a single HTTP request."""
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise ApiError(
            status_code=503,
            code="database_unavailable",
            message="Database connection is not configured.",
        )

    engine = get_engine(database_url)
    with Session(engine, expire_on_commit=False) as session:
        yield session
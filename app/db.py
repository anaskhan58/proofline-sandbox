"""Database engine, connection pool and session handling."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings


class Base(DeclarativeBase):
    pass


def build_engine(
    url: str, pool_size: int, max_overflow: int, pool_timeout: int
) -> Engine:
    """Create the SQLAlchemy engine.

    For PostgreSQL we use a QueuePool: each process keeps up to `pool_size`
    open connections and may temporarily open `max_overflow` extra ones.
    The worst case per process is therefore pool_size + max_overflow.
    """
    if url.startswith("sqlite"):
        # Used by the test suite only (in-memory database, no pooling).
        return create_engine(
            url, connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    return create_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=pool_timeout,
        pool_pre_ping=True,  # drop dead connections before using them
        pool_recycle=1800,  # recycle connections every 30 minutes
    )


engine = build_engine(
    settings.database_url,
    settings.db_pool_size,
    settings.db_max_overflow,
    settings.db_pool_timeout,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

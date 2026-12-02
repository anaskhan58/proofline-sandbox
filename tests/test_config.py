from app.config import load_settings
from app.db import build_engine


def test_pool_settings_read_from_environment(monkeypatch):
    monkeypatch.setenv("DB_POOL_SIZE", "7")
    monkeypatch.setenv("DB_MAX_OVERFLOW", "3")
    settings = load_settings()
    assert settings.db_pool_size == 7
    assert settings.db_max_overflow == 3


def test_postgres_engine_uses_bounded_pool():
    # create_engine does not connect, so no database is needed here.
    engine = build_engine("postgresql+psycopg2://u:p@localhost/db", 5, 5, 30)
    assert engine.pool.size() == 5
    assert engine.pool._max_overflow == 5

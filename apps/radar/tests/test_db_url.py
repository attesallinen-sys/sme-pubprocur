"""Database URL normalization (psycopg3 vs SQLAlchemy default dialect)."""

from radar.db import normalize_database_url


def test_normalize_postgresql_to_psycopg3() -> None:
    assert (
        normalize_database_url("postgresql://radar:radar_dev@localhost:5432/radar")
        == "postgresql+psycopg://radar:radar_dev@localhost:5432/radar"
    )


def test_normalize_postgres_alias() -> None:
    assert (
        normalize_database_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    )


def test_passthrough_explicit_psycopg() -> None:
    u = "postgresql+psycopg://u:p@localhost/db"
    assert normalize_database_url(u) == u
